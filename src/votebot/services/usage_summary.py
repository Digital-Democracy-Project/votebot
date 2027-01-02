"""Usage counters for monitoring (VOTEBOT-125, docs/USAGE-SUMMARY.md): per-minute aggregates in VoteBot's own Redis.

Off unless `usage_summary_enabled` AND the token are set (the salt is optional, see `visitor_salt`): then `record_message` returns before any Redis
call. Aggregates only: counts, token totals, first-token samples, and the visitor as a keyed hash (never the raw id).
No message text, ip or session id ever reaches Redis, a log line or the summary. Writes are fire-and-forget: a Redis
error is swallowed (one rate-limited warning) and never touches a chat.
"""

import asyncio
import hashlib
import hmac
import re
import time
from datetime import UTC, datetime
from typing import Any

import structlog

from votebot.config import Settings, get_settings
from votebot.services.redis_store import get_redis_store

logger = structlog.get_logger()

PREFIX = "votebot:usage:"
BUCKET_TTL_S = 4200  # about 70 minutes: the longest window is 60
MAX_VISITORS_PER_MINUTE = 500  # bounded memory: a visitor past this is not tracked (counted in messages only)
MAX_FIRST_TOKEN_SAMPLES = 200  # per minute
MAX_MINUTES = 60
DEFAULT_MINUTES = 15
HASH_LENGTH = 12  # hex characters of the keyed hash
REDIS_TIMEOUT_S = 2.0
WARN_EVERY_S = 300

_last_warning = 0.0
_pending: set[asyncio.Task] = set()


# Fixed context string for deriving the visitor-hash key from the token (changing it changes every hash).
SALT_CONTEXT = b"votebot-usage-summary-visitor-hash-v1"


def usage_summary_active(settings: Settings) -> bool:
    """True only when the feature is on and the token is set (fail closed). The salt is optional."""
    return bool(settings.usage_summary_enabled and settings.usage_summary_token.get_secret_value())


def visitor_salt(settings: Settings) -> str:
    """The key of the visitor hash: the explicit `usage_summary_salt` when set (old behaviour), else derived from the token.

    Derived as HMAC-SHA256(key=token, message=fixed context) rather than using the token itself: the token is the bearer
    secret the monitor sends on every request, so the hash key must not equal it (a leaked hash key must not be a usable
    token, and the domain-separating context keeps the two uses apart). Rotating the token changes the hashes, which is
    harmless: the route only looks back 60 minutes.
    """
    explicit = settings.usage_summary_salt.get_secret_value()
    if explicit:
        return explicit
    token = settings.usage_summary_token.get_secret_value()
    return hmac.new(token.encode(), SALT_CONTEXT, hashlib.sha256).hexdigest()


def visitor_hash(visitor_id: str, salt: str) -> str:
    """A keyed, truncated hash of the visitor id: stable for one salt, different for another, not reversible."""
    return hmac.new(salt.encode(), visitor_id.encode(), hashlib.sha256).hexdigest()[:HASH_LENGTH]


def _warn_once_in_a_while(error: Exception) -> None:
    global _last_warning
    now = time.monotonic()
    if now - _last_warning >= WARN_EVERY_S:
        _last_warning = now
        logger.warning("Usage summary: Redis write failed; chats are unaffected", error_type=type(error).__name__)


def _clean_type(error_type: str | None) -> str:
    return re.sub(r"[^a-z0-9_]", "_", (error_type or "unknown").lower())[:40]


async def record_message(
    *,
    visitor_id: str | None,
    error: bool,
    error_type: str | None,
    first_token_ms: int | None,
    tokens_in: int = 0,
    tokens_out: int = 0,
    tokens_unavailable: bool = False,
    tokens_unsplit: int = 0,
) -> None:
    """Add one finished message to this minute's counters. Never raises."""
    try:
        settings = get_settings()
        if not usage_summary_active(settings):
            return
        client = get_redis_store().client
        if client is None:
            return
        minute = int(time.time() // 60)
        base = f"{PREFIX}{minute}:"
        counts = {"messages": 1}
        if error:
            counts["errors"] = 1
            counts[f"err:{_clean_type(error_type)}"] = 1
        if tokens_in:
            counts["tokens_in"] = tokens_in
        if tokens_out:
            counts["tokens_out"] = tokens_out
        if tokens_unsplit:
            counts["tokens_unsplit"] = tokens_unsplit
        if tokens_unavailable:
            counts["tokens_unavailable"] = 1
        async with asyncio.timeout(REDIS_TIMEOUT_S):
            pipe = client.pipeline()
            for field_name, amount in counts.items():
                pipe.hincrby(base + "c", field_name, amount)
            pipe.expire(base + "c", BUCKET_TTL_S)
            if first_token_ms is not None:
                pipe.rpush(base + "f", int(first_token_ms))
                pipe.ltrim(base + "f", -MAX_FIRST_TOKEN_SAMPLES, -1)
                pipe.expire(base + "f", BUCKET_TTL_S)
            await pipe.execute()
            if visitor_id:
                hashed = visitor_hash(visitor_id, visitor_salt(settings))
                if await client.hexists(base + "v", hashed) or await client.hlen(base + "v") < MAX_VISITORS_PER_MINUTE:
                    await client.hincrby(base + "v", hashed, 1)
                    await client.expire(base + "v", BUCKET_TTL_S)
    except Exception as e:  # noqa: BLE001 - monitoring must never break a chat
        _warn_once_in_a_while(e)


def schedule_record(**kwargs: Any) -> None:
    """Fire-and-forget `record_message` (no Redis call, no task, when the feature is off)."""
    try:
        if not usage_summary_active(get_settings()):
            return
        task = asyncio.get_running_loop().create_task(record_message(**kwargs))
        _pending.add(task)
        task.add_done_callback(_pending.discard)
    except Exception as e:  # noqa: BLE001
        _warn_once_in_a_while(e)


def _percentile(sorted_values: list[int], pct: float) -> int | None:
    if not sorted_values:
        return None
    index = min(len(sorted_values) - 1, max(0, int(round(pct * (len(sorted_values) - 1)))))
    return sorted_values[index]


async def build_summary(minutes: int) -> dict[str, Any]:
    """The aggregates for the last `minutes` minutes (clamped 1..60). Only counts, hashes and numbers."""
    minutes = max(1, min(MAX_MINUTES, minutes))
    client = get_redis_store().client
    now_minute = int(time.time() // 60)
    totals: dict[str, int] = {}
    visitors: dict[str, int] = {}
    samples: list[int] = []
    if client is not None:
        async with asyncio.timeout(REDIS_TIMEOUT_S):
            pipe = client.pipeline()
            for minute in range(now_minute - minutes + 1, now_minute + 1):
                base = f"{PREFIX}{minute}:"
                pipe.hgetall(base + "c")
                pipe.hgetall(base + "v")
                pipe.lrange(base + "f", 0, -1)
            results = await pipe.execute()
        for i in range(0, len(results), 3):
            for name, value in (results[i] or {}).items():
                totals[name] = totals.get(name, 0) + int(value)
            for name, value in (results[i + 1] or {}).items():
                visitors[name] = visitors.get(name, 0) + int(value)
            samples.extend(int(v) for v in (results[i + 2] or []))
    samples.sort()
    top = sorted(visitors.items(), key=lambda item: (-item[1], item[0]))[:3]
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "minutes": minutes,
        "messages": totals.get("messages", 0),
        "errors": totals.get("errors", 0),
        "errors_by_type": {k[4:]: v for k, v in sorted(totals.items()) if k.startswith("err:")},
        "distinct_visitors": len(visitors),
        "top_visitors": [{"visitor_hash": name, "messages": count} for name, count in top],
        "tokens_in": totals.get("tokens_in", 0),
        "tokens_out": totals.get("tokens_out", 0),
        "tokens_unsplit": totals.get("tokens_unsplit", 0),
        "tokens_unavailable": totals.get("tokens_unavailable", 0),
        "first_token_ms": {
            "p50": _percentile(samples, 0.5),
            "p95": _percentile(samples, 0.95),
            "samples": len(samples),
        },
    }
