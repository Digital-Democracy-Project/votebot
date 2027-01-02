"""VOTEBOT-125: streamed token counts and the off-by-default, token-protected usage-summary route. Fakes only: no
network, no real Redis, no model call."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.unit.streaming_fakes import FakeClient, text
from tests.unit.test_votebot119_logging import ChatClient, _completed_with, _llm, _usage
from votebot.api.routes import usage_summary as route_module
from votebot.api.routes.usage_summary import router
from votebot.api.schemas.chat import PageContext
from votebot.config import Settings
from votebot.core.agent import VoteBotAgent
from votebot.core.retrieval import RetrievalResult
from votebot.services import usage_summary as us
from votebot.services.llm import StreamChunk

TOKEN = "tok-sentinel-7731"
SALT = "salt-sentinel-1"
VISITOR = "VISITOR-RAW-SENTINEL-5521"
IP = "203.0.113.77"
SESSION = "SESSION-SENTINEL-9902"
MESSAGE = "MESSAGE-TEXT-SENTINEL how do I vote"


class FakePipe:
    def __init__(self, redis):
        self.redis, self.ops = redis, []

    def __getattr__(self, name):
        def add(*args):
            self.ops.append((name, args))
            return self

        return add

    async def execute(self):
        if self.redis.fail:
            raise ConnectionError("redis down")
        return [getattr(self.redis, f"_{n}")(*a) for n, a in self.ops]


class FakeRedis:
    """Just enough of redis.asyncio for the counters; keeps every key and value so tests can read them all."""

    def __init__(self, fail=False):
        self.data, self.ttls, self.fail, self.writes = {}, {}, fail, 0

    def pipeline(self):
        return FakePipe(self)

    def _hincrby(self, key, f, n):
        self.writes += 1
        h = self.data.setdefault(key, {})
        h[f] = int(h.get(f, 0)) + n

    def _expire(self, key, ttl):
        self.writes += 1
        self.ttls[key] = ttl

    def _rpush(self, key, v):
        self.writes += 1
        self.data.setdefault(key, []).append(str(v))

    def _ltrim(self, key, a, b):
        self.writes += 1
        self.data[key] = self.data[key][a:] if a < 0 else self.data[key][a : b + 1]

    def _hgetall(self, key):
        return {k: str(v) for k, v in self.data.get(key, {}).items()}

    def _lrange(self, key, a, b):
        return list(self.data.get(key, []))

    async def hexists(self, key, f):
        return f in self.data.get(key, {})

    async def hlen(self, key):
        return len(self.data.get(key, {}))

    async def hincrby(self, key, f, n):
        if self.fail:
            raise ConnectionError("redis down")
        self._hincrby(key, f, n)

    async def expire(self, key, ttl):
        self._expire(key, ttl)


def settings(**kw):
    base = dict(usage_summary_enabled=True, usage_summary_token=TOKEN, usage_summary_salt=SALT, _env_file=None)
    base.update(kw)
    return Settings(**base)


@pytest.fixture
def env():
    """(redis, set_settings): the module's settings and Redis store are fakes."""
    redis = FakeRedis()
    holder = {"s": settings()}
    store = SimpleNamespace(client=redis)
    us._last_warning = 0.0
    with patch.object(us, "get_settings", lambda: holder["s"]), patch.object(route_module, "get_settings", lambda: holder["s"]), \
            patch.object(us, "get_redis_store", lambda: store):
        yield redis, holder


def client():
    app = FastAPI()
    app.include_router(router, prefix="/votebot/v1")
    return TestClient(app)


def get(path="/votebot/v1/usage-summary", token=TOKEN, **params):
    headers = {"Authorization": f"Bearer {token}"} if token is not None else {}
    return client().get(path, headers=headers, params=params)


async def record(**kw):
    args = dict(visitor_id=VISITOR, error=False, error_type=None, first_token_ms=100)
    args.update(kw)
    await us.record_message(**args)


# ---------- off by default / fail closed ----------

def test_off_is_404_and_writes_nothing(env):
    redis, holder = env
    holder["s"] = settings(usage_summary_enabled=False)
    asyncio.run(record())
    async def go():
        us.schedule_record(visitor_id=VISITOR, error=False, error_type=None, first_token_ms=1)
        assert not us._pending  # no task is even started

    asyncio.run(go())
    assert redis.writes == 0 and redis.data == {}
    assert get().status_code == 404 and get().json() == {"detail": "Not Found"}


def test_default_settings_are_off_with_empty_secrets():
    s = Settings(_env_file=None)
    assert s.usage_summary_enabled is False and not us.usage_summary_active(s)
    assert s.usage_summary_token.get_secret_value() == "" and s.usage_summary_salt.get_secret_value() == ""


def test_enabled_with_an_empty_token_stays_404_and_writes_nothing(env):
    redis, holder = env
    holder["s"] = settings(usage_summary_token="")
    asyncio.run(record())
    assert redis.writes == 0
    assert get(token="").status_code == 404 and get().status_code == 404


# ---------- auth ----------

def test_missing_or_wrong_token_is_401(env):
    assert get(token=None).status_code == 401
    assert get(token="wrong").status_code == 401
    assert get(token=TOKEN + "x").status_code == 401
    assert client().get("/votebot/v1/usage-summary", headers={"Authorization": f"Basic {TOKEN}"}).status_code == 401


# ---------- aggregates ----------

def test_the_summary_aggregates(env):
    async def go():
        await record(first_token_ms=100, tokens_in=10, tokens_out=5)
        await record(first_token_ms=300, tokens_in=20, tokens_out=7, visitor_id="other")
        await record(error=True, error_type="processing_error", first_token_ms=None, tokens_unavailable=True)
        await record(visitor_id=None, first_token_ms=900, tokens_unsplit=40)

    asyncio.run(go())
    r = get()
    assert r.status_code == 200
    body = r.json()
    assert body["messages"] == 4 and body["errors"] == 1 and body["errors_by_type"] == {"processing_error": 1}
    assert body["distinct_visitors"] == 2
    assert body["tokens_in"] == 30 and body["tokens_out"] == 12 and body["tokens_unavailable"] == 1
    assert body["tokens_unsplit"] == 40
    assert body["first_token_ms"] == {"p50": 300, "p95": 900, "samples": 3}
    assert body["generated_at"]
    assert body["top_visitors"][0]["messages"] == 2  # VISITOR sent 2 (the error one too)


def test_only_the_last_n_minutes_count(env):
    redis, _ = env
    with patch.object(us.time, "time", lambda: 6000 * 60):
        asyncio.run(record())
    with patch.object(us.time, "time", lambda: 6010 * 60):
        asyncio.run(record())
        assert asyncio.run(us.build_summary(5))["messages"] == 1
        assert asyncio.run(us.build_summary(15))["messages"] == 2


def test_a_visitor_is_summed_across_minutes(env):
    for minute in (7000, 7001):
        with patch.object(us.time, "time", lambda m=minute: m * 60):
            asyncio.run(record())
    with patch.object(us.time, "time", lambda: 7001 * 60):
        top = asyncio.run(us.build_summary(5))
    assert top["distinct_visitors"] == 1 and top["top_visitors"][0]["messages"] == 2


def test_minutes_is_clamped(env):
    assert get(minutes=0).json()["minutes"] == 1
    assert get(minutes=-5).json()["minutes"] == 1
    assert get(minutes=999).json()["minutes"] == 60
    assert get().json()["minutes"] == 15
    assert get(minutes=30).json()["minutes"] == 30


def test_buckets_expire_and_memory_is_bounded(env):
    redis, _ = env
    with patch.object(us, "MAX_VISITORS_PER_MINUTE", 3), patch.object(us, "MAX_FIRST_TOKEN_SAMPLES", 2):
        async def go():
            for i in range(6):
                await record(visitor_id=f"v{i}", first_token_ms=i)

        asyncio.run(go())
    assert set(redis.ttls) == set(redis.data) and all(t == us.BUCKET_TTL_S for t in redis.ttls.values())  # every key expires
    (vkey,) = [k for k in redis.data if k.endswith(":v")]
    (fkey,) = [k for k in redis.data if k.endswith(":f")]
    assert len(redis.data[vkey]) == 3
    assert redis.data[fkey] == ["4", "5"]


# ---------- privacy ----------

def test_nothing_personal_reaches_the_response_redis_or_logs(env):
    redis, _ = env
    logged: list = []
    with patch.object(us, "logger", SimpleNamespace(warning=lambda *a, **k: logged.append((a, k)))):
        asyncio.run(record())
        asyncio.run(record(error=True, error_type="processing_error"))
        body = json.dumps(get().json())
    everything = body + json.dumps(redis.data) + json.dumps(list(redis.data)) + json.dumps(logged, default=str)
    for secret in (VISITOR, IP, SESSION, MESSAGE, SALT, TOKEN):
        assert secret not in everything


def test_top_visitors_are_stable_salted_hashes(env):
    _, holder = env

    async def go():
        for _ in range(3):
            await record(visitor_id="a")
        for _ in range(2):
            await record(visitor_id="b")
        await record(visitor_id="c")
        await record(visitor_id="d")

    asyncio.run(go())
    top = get().json()["top_visitors"]
    assert [t["messages"] for t in top] == [3, 2, 1] and len(top) == 3
    assert top[0]["visitor_hash"] == us.visitor_hash("a", SALT) and top[1]["visitor_hash"] == us.visitor_hash("b", SALT)
    assert all(t["visitor_hash"] not in ("a", "b", "c", "d") and len(t["visitor_hash"]) == us.HASH_LENGTH for t in top)
    assert us.visitor_hash("a", SALT) == us.visitor_hash("a", SALT)
    assert us.visitor_hash("a", SALT) != us.visitor_hash("a", "another-salt")


# ---------- one secret only: the salt is derived from the token (VOTEBOT-125, "drop the salt") ----------

def _top_hashes(token=TOKEN):
    async def go():
        await record(visitor_id="a")
        await record(visitor_id="a")
        await record(visitor_id="b")

    asyncio.run(go())
    return [t["visitor_hash"] for t in get(token=token).json()["top_visitors"]]


def test_without_a_salt_the_route_works_on_the_token_alone_with_stable_non_raw_hashes(env):
    redis, holder = env
    holder["s"] = settings(usage_summary_salt="")
    assert us.usage_summary_active(holder["s"])
    first = _top_hashes()
    assert len(first) == 2 and all(h not in ("a", "b") and len(h) == us.HASH_LENGTH for h in first)
    assert first == [us.visitor_hash("a", us.visitor_salt(holder["s"])), us.visitor_hash("b", us.visitor_salt(holder["s"]))]
    redis.data.clear()  # a new run under the same token: same hashes
    assert _top_hashes() == first
    assert us.visitor_salt(holder["s"]) != TOKEN  # the derived key is never the raw bearer token
    everything = json.dumps(get().json()) + json.dumps(redis.data)
    assert TOKEN not in everything and us.visitor_salt(holder["s"]) not in everything


def test_the_derived_salt_is_hmac_sha256_of_a_fixed_context_keyed_by_the_token():
    import hashlib
    import hmac

    expected = hmac.new(TOKEN.encode(), b"votebot-usage-summary-visitor-hash-v1", hashlib.sha256).hexdigest()
    assert us.visitor_salt(settings(usage_summary_salt="")) == expected
    assert expected != hashlib.sha256(TOKEN.encode()).hexdigest()


def test_an_explicit_salt_is_used_as_before(env):
    redis, holder = env
    holder["s"] = settings(usage_summary_salt=SALT)
    assert us.visitor_salt(holder["s"]) == SALT
    assert _top_hashes()[0] == us.visitor_hash("a", SALT)
    assert us.visitor_hash("a", SALT) != us.visitor_hash("a", us.visitor_salt(settings(usage_summary_salt="")))


def test_rotating_the_token_changes_the_derived_hashes(env):
    redis, holder = env
    holder["s"] = settings(usage_summary_salt="")
    before = _top_hashes()
    redis.data.clear()
    holder["s"] = settings(usage_summary_salt="", usage_summary_token="rotated-token-sentinel-9")
    after = _top_hashes(token="rotated-token-sentinel-9")
    assert before and after and set(before).isdisjoint(after)


def test_no_token_means_the_route_is_off_even_with_a_salt(env):
    redis, holder = env
    holder["s"] = settings(usage_summary_token="", usage_summary_salt=SALT)
    assert not us.usage_summary_active(holder["s"])
    asyncio.run(record())
    assert redis.writes == 0 and get(token="").status_code == 404


# ---------- Redis trouble ----------

def test_redis_errors_are_swallowed_with_one_warning(env):
    redis, _ = env
    redis.fail = True
    warnings: list = []
    with patch.object(us, "logger", SimpleNamespace(warning=lambda *a, **k: warnings.append(a))):
        for _ in range(5):
            asyncio.run(record())
    assert len(warnings) == 1


# ---------- streaming tokens ----------

def test_streamed_answers_carry_the_providers_usage():
    chat = asyncio.run(_collect_chunks(_llm(ChatClient(usage=SimpleNamespace(prompt_tokens=120, completion_tokens=30)))))
    assert chat[-1].done and (chat[-1].usage.input_tokens, chat[-1].usage.output_tokens) == (120, 30)
    resp = asyncio.run(
        _collect_chunks(_llm(FakeClient(scripts=[[text("A"), _completed_with(_usage(50, 7))]])), enable_web_search=True)
    )
    assert (resp[-1].usage.input_tokens, resp[-1].usage.output_tokens) == (50, 7)
    none = asyncio.run(_collect_chunks(_llm(ChatClient(usage=None))))
    assert none[-1].usage is not None and none[-1].usage.reported is False


async def _collect_chunks(llm, **kw):
    return [c async for c in llm.stream(messages=[{"role": "user", "content": "hi"}], **kw)]


def _agent(usage, redis_fail=False):
    agent = VoteBotAgent.__new__(VoteBotAgent)
    agent.settings = Settings(pinecone_index_name="ddp-knowledge-base", _env_file=None)

    async def retrieve(**kwargs):
        return RetrievalResult(chunks=[], query_used="q", filters_applied={}, total_retrieved=0)

    async def stream(**kwargs):
        yield StreamChunk(text="ok")
        yield StreamChunk(text="", done=True, usage=usage)

    agent.retrieval = SimpleNamespace(retrieve=retrieve)
    agent.llm = SimpleNamespace(stream=stream)
    agent._should_use_bill_votes_tool = lambda *a, **k: False
    agent._legislator_context_from_api_v3 = AsyncMock(return_value="")
    return agent


async def _run_stream(agent):
    page = PageContext(type="general", title="t")
    with patch("votebot.services.query_logger.get_query_logger", lambda: None):
        out = [
            c
            async for c in agent.process_message_stream(
                message=MESSAGE, session_id=SESSION, page_context=page, visitor_id=VISITOR, client_ip=IP
            )
        ]
        await asyncio.gather(*list(us._pending))
    return out


def test_a_streamed_answer_counts_nonzero_tokens_through_the_agent(env):
    from votebot.services.llm import _AnswerUsage

    usage = _AnswerUsage("chat_completions")
    usage.add(SimpleNamespace(prompt_tokens=120, completion_tokens=30))
    asyncio.run(_run_stream(_agent(usage)))
    body = get().json()
    assert body["messages"] == 1 and body["tokens_in"] == 120 and body["tokens_out"] == 30
    assert body["tokens_unavailable"] == 0


def test_a_streamed_answer_without_usage_counts_tokens_unavailable(env):
    from votebot.services.llm import _AnswerUsage

    usage = _AnswerUsage("responses")
    usage.add(None)
    asyncio.run(_run_stream(_agent(usage)))
    asyncio.run(_run_stream(_agent(None)))
    body = get().json()
    assert body["messages"] == 2 and body["tokens_in"] == 0 and body["tokens_unavailable"] == 2


def test_a_redis_failure_does_not_break_a_streamed_answer(env):
    redis, _ = env
    redis.fail = True
    from votebot.services.llm import _AnswerUsage

    usage = _AnswerUsage("chat_completions")
    usage.add(SimpleNamespace(prompt_tokens=1, completion_tokens=1))
    chunks = asyncio.run(_run_stream(_agent(usage)))
    assert chunks[-1].done and "ok" in "".join(c.text for c in chunks)


def test_with_the_feature_off_a_streamed_answer_makes_no_redis_call(env):
    redis, holder = env
    holder["s"] = settings(usage_summary_enabled=False)
    from votebot.services.llm import _AnswerUsage

    usage = _AnswerUsage("chat_completions")
    usage.add(SimpleNamespace(prompt_tokens=1, completion_tokens=1))
    asyncio.run(_run_stream(_agent(usage)))
    assert redis.writes == 0 and redis.data == {}
