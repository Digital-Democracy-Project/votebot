"""Redis client wrapper for cross-worker shared state and pub/sub.

Provides:
- Thread-to-session mapping (Redis hash) for Slack handoff routing
- Pub/sub for agent event delivery across uvicorn workers
- Graceful fallback: all methods no-op when Redis is unavailable
"""

import asyncio
import json
from typing import Callable, Optional

import structlog

from votebot.config import get_settings

logger = structlog.get_logger()

# Redis key constants
THREAD_HASH_KEY = "votebot:threads"
AGENT_EVENTS_CHANNEL = "votebot:agent_events"
ACTIVE_JURISDICTIONS_KEY = "votebot:active_jurisdictions"
SCHEDULER_LOCK_KEY = "votebot:scheduler:leader"
SCHEDULER_LOCK_TTL = 300  # 5 minutes
SYNC_CHECKPOINT_PREFIX = "votebot:sync:checkpoint:"
SYNC_CHECKPOINT_TTL = 86400  # 24 hours
BILL_VERSION_PREFIX = "votebot:bill_version:"
BILL_VERSION_TTL = 86400 * 90  # 90 days
SESSION_PREFIX = "votebot:session:"
SESSION_TTL = 7200  # 2 hours since the visitor's last message: longer than the widget's 30 minutes of inactivity
SESSION_REDIS_TIMEOUT = 2.0  # seconds: a Redis that hangs must not hold up a chat message or a connection


class RedisStore:
    """Thin wrapper around redis.asyncio for shared state + pub/sub."""

    def __init__(self):
        self._client = None
        self._pubsub = None
        self._subscriber_task: Optional[asyncio.Task] = None

    @property
    def is_available(self) -> bool:
        return self._client is not None

    @property
    def client(self):
        """The connected redis client, or None (for callers that need pipelines, e.g. the usage counters)."""
        return self._client

    async def connect(self):
        """Connect to Redis. Called from main.py lifespan startup."""
        try:
            import redis.asyncio as aioredis

            settings = get_settings()
            self._client = aioredis.from_url(
                settings.redis_url,
                decode_responses=True,
            )
            # Verify connectivity
            await self._client.ping()
            logger.info("Redis connected for cross-worker state", url=settings.redis_url)
        except Exception as e:
            logger.warning(
                "Redis unavailable — falling back to in-memory state (single-worker only)",
                error=str(e),
            )
            self._client = None

    async def disconnect(self):
        """Disconnect from Redis. Called from main.py lifespan shutdown."""
        if self._subscriber_task and not self._subscriber_task.done():
            self._subscriber_task.cancel()
            try:
                await self._subscriber_task
            except asyncio.CancelledError:
                pass
            self._subscriber_task = None

        if self._pubsub:
            try:
                await self._pubsub.unsubscribe(AGENT_EVENTS_CHANNEL)
                await self._pubsub.close()
            except Exception:
                pass
            self._pubsub = None

        if self._client:
            try:
                await self._client.close()
            except Exception:
                pass
            self._client = None
            logger.info("Redis disconnected")

    # -- Thread-to-session mapping (Redis hash) --

    async def set_thread_mapping(self, thread_ts: str, session_id: str):
        """Store thread_ts → session_id mapping in Redis."""
        if not self._client:
            return
        try:
            await self._client.hset(THREAD_HASH_KEY, thread_ts, session_id)
        except Exception as e:
            logger.error("Redis: failed to set thread mapping", error=str(e))

    async def get_session_for_thread(self, thread_ts: str) -> Optional[str]:
        """Look up session_id for a Slack thread_ts from Redis."""
        if not self._client:
            return None
        try:
            return await self._client.hget(THREAD_HASH_KEY, thread_ts)
        except Exception as e:
            logger.error("Redis: failed to get thread mapping", error=str(e))
            return None

    async def remove_thread_mapping(self, thread_ts: str):
        """Remove a thread_ts mapping from Redis."""
        if not self._client:
            return
        try:
            await self._client.hdel(THREAD_HASH_KEY, thread_ts)
        except Exception as e:
            logger.error("Redis: failed to remove thread mapping", error=str(e))

    # -- Chat sessions (history, handoff state), so any worker can serve a reconnecting visitor --

    async def save_session(self, session_id: str, session: dict):
        """Store a chat session (JSON, refreshed TTL). A visitor who reconnects lands on whichever worker accepts
        the connection, and must find the history and the handoff state the last worker left."""
        if not self._client:
            return
        try:
            await asyncio.wait_for(
                self._client.set(f"{SESSION_PREFIX}{session_id}", json.dumps(session, default=str), ex=SESSION_TTL),
                SESSION_REDIS_TIMEOUT,
            )
        except Exception as e:
            logger.error("Redis: failed to save session", session_id=session_id, error=str(e))

    async def load_session(self, session_id: str) -> dict | None:
        """The stored chat session, or None (not stored, expired, or Redis is down)."""
        if not self._client:
            return None
        try:
            data = await asyncio.wait_for(self._client.get(f"{SESSION_PREFIX}{session_id}"), SESSION_REDIS_TIMEOUT)
            session = json.loads(data) if data else None
            if isinstance(session, dict):
                return session
            if session is not None:
                logger.error("Redis: stored session is not an object; ignoring it", session_id=session_id)
        except Exception as e:
            logger.error("Redis: failed to load session", session_id=session_id, error=str(e))
        return None

    # -- Sync task storage --

    SYNC_TASK_PREFIX = "votebot:sync:task:"
    SYNC_TASK_TTL = 86400  # 24 hours

    async def set_sync_task(self, task_id: str, task_data: dict):
        """Store sync task state in Redis with TTL."""
        if not self._client:
            return
        try:
            await self._client.set(
                f"{self.SYNC_TASK_PREFIX}{task_id}",
                json.dumps(task_data),
                ex=self.SYNC_TASK_TTL,
            )
        except Exception as e:
            logger.error("Redis: failed to set sync task", task_id=task_id, error=str(e))

    async def get_sync_task(self, task_id: str) -> dict | None:
        """Retrieve sync task state from Redis."""
        if not self._client:
            return None
        try:
            data = await self._client.get(f"{self.SYNC_TASK_PREFIX}{task_id}")
            if data:
                return json.loads(data)
        except Exception as e:
            logger.error("Redis: failed to get sync task", task_id=task_id, error=str(e))
        return None

    # -- Sync checkpoint tracking --

    async def add_sync_checkpoint(self, task_id: str, item_id: str):
        """Record a completed item ID for a sync task (SADD + TTL refresh)."""
        if not self._client:
            return
        try:
            key = f"{SYNC_CHECKPOINT_PREFIX}{task_id}"
            await self._client.sadd(key, item_id)
            await self._client.expire(key, SYNC_CHECKPOINT_TTL)
        except Exception as e:
            logger.error("Redis: failed to add sync checkpoint", task_id=task_id, error=str(e))

    async def get_sync_checkpoints(self, task_id: str) -> set[str]:
        """Get all completed item IDs for a sync task."""
        if not self._client:
            return set()
        try:
            return await self._client.smembers(f"{SYNC_CHECKPOINT_PREFIX}{task_id}")
        except Exception as e:
            logger.error("Redis: failed to get sync checkpoints", task_id=task_id, error=str(e))
            return set()

    async def copy_sync_checkpoints(self, from_task_id: str, to_task_id: str) -> int:
        """Copy checkpoints from a previous task to a new one for resume.

        Returns the number of checkpoints copied.
        """
        if not self._client:
            return 0
        try:
            src_key = f"{SYNC_CHECKPOINT_PREFIX}{from_task_id}"
            dst_key = f"{SYNC_CHECKPOINT_PREFIX}{to_task_id}"
            # COPY command (Redis 6.2+). Fall back to SUNIONSTORE if unavailable.
            try:
                await self._client.copy(src_key, dst_key, replace=True)
            except Exception:
                await self._client.sunionstore(dst_key, src_key)
            await self._client.expire(dst_key, SYNC_CHECKPOINT_TTL)
            count = await self._client.scard(dst_key)
            return count
        except Exception as e:
            logger.error(
                "Redis: failed to copy sync checkpoints",
                from_task_id=from_task_id,
                to_task_id=to_task_id,
                error=str(e),
            )
            return 0

    # -- Active jurisdictions tracking --

    async def add_active_jurisdiction(self, code: str):
        """Register a jurisdiction as actively tracked."""
        if not self._client:
            return
        try:
            await self._client.sadd(ACTIVE_JURISDICTIONS_KEY, code.upper())
        except Exception as e:
            logger.warning("Redis: failed to add active jurisdiction", code=code, error=str(e))

    async def get_active_jurisdictions(self) -> set[str]:
        """Get all actively tracked jurisdictions."""
        if not self._client:
            return set()
        try:
            return await self._client.smembers(ACTIVE_JURISDICTIONS_KEY)
        except Exception as e:
            logger.warning("Redis: failed to get active jurisdictions", error=str(e))
            return set()

    # -- Scheduler leader election --

    async def acquire_scheduler_lock(self, worker_id: str) -> bool:
        """Try to become the scheduler leader. Returns True if lock acquired."""
        if not self._client:
            return True  # No Redis = single-worker mode, always lead
        try:
            acquired = await self._client.set(
                SCHEDULER_LOCK_KEY, worker_id, nx=True, ex=SCHEDULER_LOCK_TTL
            )
            return bool(acquired)
        except Exception as e:
            logger.warning("Redis: failed to acquire scheduler lock", error=str(e))
            return True  # Degrade gracefully: run scheduler anyway

    async def refresh_scheduler_lock(self, worker_id: str) -> bool:
        """Refresh the scheduler leader lock. Returns False if lock was lost."""
        if not self._client:
            return True
        try:
            # Only refresh if we still own the lock
            current = await self._client.get(SCHEDULER_LOCK_KEY)
            if current == worker_id:
                await self._client.expire(SCHEDULER_LOCK_KEY, SCHEDULER_LOCK_TTL)
                return True
            return False
        except Exception as e:
            logger.warning("Redis: failed to refresh scheduler lock", error=str(e))
            return True  # Keep running on error

    async def release_scheduler_lock(self, worker_id: str):
        """Release the scheduler leader lock if we still own it."""
        if not self._client:
            return
        try:
            current = await self._client.get(SCHEDULER_LOCK_KEY)
            if current == worker_id:
                await self._client.delete(SCHEDULER_LOCK_KEY)
        except Exception as e:
            logger.warning("Redis: failed to release scheduler lock", error=str(e))

    # -- Bill version tracking --

    async def set_bill_version(self, webflow_id: str, version_data: dict):
        """Store last-ingested version info for a bill.

        Args:
            webflow_id: Webflow item ID for the bill
            version_data: Dict with version_date, version_note, text_url, media_type, last_checked
        """
        if not self._client:
            return
        try:
            await self._client.set(
                f"{BILL_VERSION_PREFIX}{webflow_id}",
                json.dumps(version_data),
                ex=BILL_VERSION_TTL,
            )
        except Exception as e:
            logger.error("Redis: failed to set bill version", webflow_id=webflow_id, error=str(e))

    async def get_bill_version(self, webflow_id: str) -> dict | None:
        """Retrieve last-ingested version info for a bill.

        Args:
            webflow_id: Webflow item ID for the bill

        Returns:
            Dict with version info or None if not cached/unavailable
        """
        if not self._client:
            return None
        try:
            data = await self._client.get(f"{BILL_VERSION_PREFIX}{webflow_id}")
            if data:
                return json.loads(data)
        except Exception as e:
            logger.error("Redis: failed to get bill version", webflow_id=webflow_id, error=str(e))
        return None

    # -- Pub/sub for agent events --

    async def publish_agent_event(self, event_type: str, session_id: str, payload: dict):
        """Publish an agent event to all workers."""
        if not self._client:
            return
        try:
            event = json.dumps({
                "event_type": event_type,
                "session_id": session_id,
                "payload": payload,
            })
            await self._client.publish(AGENT_EVENTS_CHANNEL, event)
        except Exception as e:
            logger.error("Redis: failed to publish agent event", error=str(e))

    async def subscribe_agent_events(self, handler: Callable):
        """Subscribe to agent events and dispatch to handler.

        Starts a background task that listens for events and calls
        handler(event_data: dict) for each one.
        """
        if not self._client:
            return

        # Don't start duplicate subscribers
        if self._subscriber_task and not self._subscriber_task.done():
            return

        self._pubsub = self._client.pubsub()
        await self._pubsub.subscribe(AGENT_EVENTS_CHANNEL)

        async def _listen():
            try:
                async for message in self._pubsub.listen():
                    if message["type"] != "message":
                        continue
                    try:
                        event_data = json.loads(message["data"])
                        await handler(event_data)
                    except json.JSONDecodeError:
                        logger.warning("Redis: invalid JSON in agent event")
                    except Exception as e:
                        logger.error("Redis: error handling agent event", error=str(e))
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.error("Redis: pub/sub listener crashed", error=str(e))

        self._subscriber_task = asyncio.create_task(_listen())
        logger.info("Redis pub/sub subscriber started", channel=AGENT_EVENTS_CHANNEL)


# Singleton
_redis_store: Optional[RedisStore] = None


def get_redis_store() -> RedisStore:
    """Get the singleton RedisStore instance."""
    global _redis_store
    if _redis_store is None:
        _redis_store = RedisStore()
    return _redis_store
