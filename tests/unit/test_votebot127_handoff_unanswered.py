"""VOTEBOT-127: a human handoff nobody answers ends by itself, so the visitor is never left in silence.

Stubs only: no Slack, no Redis, no model. The timer's sleep (`ws._wait`) is a gate the test opens and the clock
(`ws.time`) is a number the test sets, so nothing here sleeps.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from votebot.api.routes import websocket as ws
from votebot.config import Settings
from votebot.core.agent import StreamChunkData
from votebot.core.prompts import SUPPORT_EMAIL

THREAD = "1700000000.000100"


class FakeSocket:
    def __init__(self):
        self.frames: list[dict] = []

    async def accept(self):
        pass

    async def send_json(self, data):
        self.frames.append(data)

    def types(self):
        return [f["type"] for f in self.frames]


class FakeSlack:
    is_configured = True

    def __init__(self):
        self.unanswered_posts: list[str] = []
        self.relayed: list[str] = []

    async def start(self, **_):
        pass

    async def create_handoff_thread(self, **_):
        return THREAD

    async def relay_user_message(self, thread_ts, message):
        self.relayed.append(message)
        return True

    async def send_handoff_unanswered_message(self, thread_ts):
        self.unanswered_posts.append(thread_ts)
        return True


class FakeRedis:
    is_available = False

    def __init__(self):
        self.removed: list[str] = []

    async def set_thread_mapping(self, *_):
        pass

    async def remove_thread_mapping(self, thread_ts):
        self.removed.append(thread_ts)


class FakeAgent:
    async def process_message_stream(self, **_):
        yield StreamChunkData(text="Bot answer.")
        yield StreamChunkData(text="", done=True, citations=[], metadata=None)


class Env:
    """One worker: a manager with a socket, fake Slack, a gate for the timer's sleep and a clock."""

    def __init__(self, monkeypatch):
        self.clock = [1_000_000.0]
        self.waits: list[float] = []
        self.gate = asyncio.Event()
        self.slack = FakeSlack()
        self.redis = FakeRedis()
        self.socket = FakeSocket()

        async def fake_wait(seconds):
            self.waits.append(seconds)
            await self.gate.wait()

        ws.sessions.clear()
        ws.thread_to_session.clear()
        monkeypatch.setattr(ws, "time", SimpleNamespace(time=lambda: self.clock[0]))
        monkeypatch.setattr(ws, "_wait", fake_wait)
        monkeypatch.setattr(ws, "get_slack_service", lambda: self.slack)
        monkeypatch.setattr(ws, "get_redis_store", lambda: self.redis)
        monkeypatch.setattr(ws, "VoteBotAgent", FakeAgent)
        monkeypatch.setattr(ws, "manager", ws.ConnectionManager())
        try:
            import votebot.services.query_logger as query_logger

            monkeypatch.setattr(query_logger, "get_query_logger", lambda: None)
        except ImportError:
            pass
        self.manager = ws.manager

    async def start_handoff(self, session_id="s1"):
        await self.manager.connect(self.socket, session_id)
        await self.manager.initiate_handoff(session_id, "talk to a person", {"type": "general"})
        self.socket.frames.clear()
        await asyncio.sleep(0)  # let the timer task reach its wait

    @property
    def session(self):
        return ws.sessions["s1"]

    async def fire_timer(self):
        task = self.manager._handoff_timers.get("s1")
        self.clock[0] += 301
        self.gate.set()
        if task:
            await task


@pytest.fixture
def env(monkeypatch):
    return Env(monkeypatch)


def _ended_for_the_visitor(env):
    frames = env.socket.frames
    assert env.socket.types() == ["agent_left", "stream_start", "stream_chunk", "stream_end"]
    text = frames[2]["payload"]["text"]
    assert text.startswith("Nobody from our team is available right now. You're chatting with VoteBot again.")
    assert SUPPORT_EMAIL in text
    assert frames[3]["payload"]["requires_human"] is False


def test_the_setting_defaults_to_five_minutes():
    assert Settings.model_fields["handoff_unanswered_timeout_seconds"].default == 300


def test_the_support_address_is_the_one_the_prompt_names():
    from votebot.core.prompts import LIVE_STATES_UNKNOWN

    assert SUPPORT_EMAIL in LIVE_STATES_UNKNOWN


@pytest.mark.asyncio
async def test_a_timer_starts_with_the_handoff_for_the_setting_s_seconds(env):
    await env.start_handoff()
    assert env.waits == [300]
    assert env.session["handoff_started_at"] == env.clock[0]


@pytest.mark.asyncio
async def test_unanswered_handoff_ends_and_the_visitor_is_told(env):
    await env.start_handoff()
    await env.fire_timer()
    _ended_for_the_visitor(env)
    assert env.session["handoff_active"] is False
    assert env.session["handoff_started_at"] is None
    assert env.session["messages"][-1]["role"] == "assistant"
    assert env.slack.unanswered_posts == [THREAD]  # one line in the thread
    assert THREAD not in ws.thread_to_session and env.redis.removed == [THREAD]  # a late reply is not routed any more


@pytest.mark.asyncio
async def test_an_agent_reply_before_the_timer_cancels_it(env):
    await env.start_handoff()
    await env.manager._deliver_agent_message("s1", "Hi, Sam here", "Sam")
    assert "s1" not in env.manager._handoff_timers
    env.socket.frames.clear()
    await env.fire_timer()
    assert env.socket.frames == [] and env.slack.unanswered_posts == []
    assert env.session["handoff_active"] is True


@pytest.mark.asyncio
async def test_even_if_the_timer_runs_an_answered_handoff_is_left_alone(env):
    await env.start_handoff()
    task = env.manager._handoff_timers["s1"]
    env.session["agent_joined_sent"] = True  # an agent answered (the cancel was missed)
    env.clock[0] += 301
    env.gate.set()
    await task
    assert env.socket.frames == [] and env.session["handoff_active"] is True


@pytest.mark.asyncio
async def test_a_resolved_handoff_is_not_touched(env):
    await env.start_handoff()
    await env.manager._deliver_handoff_resolved("s1", THREAD)  # the checkmark
    assert "s1" not in env.manager._handoff_timers
    env.socket.frames.clear()
    await env.fire_timer()
    assert env.socket.types() == [] and env.slack.unanswered_posts == []


@pytest.mark.asyncio
async def test_a_resolved_handoff_is_not_ended_even_if_the_timer_runs(env):
    await env.start_handoff()
    task = env.manager._handoff_timers["s1"]
    env.session.update(handoff_active=False)  # resolved, the cancel was missed
    env.clock[0] += 301
    env.gate.set()
    await task
    assert env.socket.frames == [] and env.slack.unanswered_posts == []


@pytest.mark.asyncio
async def test_a_disconnect_cancels_the_timer(env):
    await env.start_handoff()
    env.manager.disconnect("s1", env.socket)
    assert "s1" not in env.manager._handoff_timers


@pytest.mark.asyncio
async def test_before_the_time_is_up_a_visitor_message_goes_to_slack(env):
    await env.start_handoff()
    env.clock[0] += 299
    await ws.handle_user_message("s1", {"message": "hello?"})
    assert env.slack.relayed == ["hello?"] and env.session["handoff_active"] is True
    assert "stream_start" not in env.socket.types()


@pytest.mark.asyncio
async def test_reconnecting_after_the_time_the_next_message_ends_it_and_the_bot_answers(env):
    await env.start_handoff()
    env.manager.disconnect("s1", env.socket)  # the visitor left; the timer went with the socket
    env.socket = FakeSocket()
    await env.manager.connect(env.socket, "s1")  # ...and came back (another worker would hold the saved session)
    env.clock[0] += 301
    await ws.handle_user_message("s1", {"message": "anyone there?"})
    types = env.socket.types()
    assert types[:4] == ["agent_left", "stream_start", "stream_chunk", "stream_end"]
    assert "Nobody from our team" in env.socket.frames[2]["payload"]["text"]
    assert "Bot answer." in "".join(f["payload"]["text"] for f in env.socket.frames if f["type"] == "stream_chunk")
    assert env.slack.relayed == [] and env.slack.unanswered_posts == [THREAD]
    assert env.session["handoff_active"] is False


@pytest.mark.asyncio
async def test_reconnecting_after_an_agent_answered_is_still_a_handoff(env):
    await env.start_handoff()
    await env.manager._deliver_agent_message("s1", "Hi, Sam here", "Sam")
    env.socket.frames.clear()
    env.clock[0] += 3600
    await ws.handle_user_message("s1", {"message": "thanks"})
    assert env.slack.relayed == ["thanks"] and env.session["handoff_active"] is True


@pytest.mark.asyncio
async def test_a_failing_slack_post_does_not_leave_the_handoff_active_or_unsaved(env):
    async def boom(_):
        raise RuntimeError("slack down")

    env.slack.send_handoff_unanswered_message = boom
    saved = []

    async def spy(session_id):
        saved.append(env.session["handoff_active"])

    env.manager.save_session = spy
    await env.start_handoff()
    await env.fire_timer()
    assert env.session["handoff_active"] is False and saved == [False]
    _ended_for_the_visitor(env)


@pytest.mark.asyncio
async def test_two_attempts_to_end_the_same_handoff_end_it_once(env):
    await env.start_handoff()
    env.clock[0] += 301
    results = await asyncio.gather(
        env.manager.end_handoff_if_unanswered("s1"), env.manager.end_handoff_if_unanswered("s1")
    )
    assert sorted(results) == [False, True]
    assert env.slack.unanswered_posts == [THREAD]
    assert [m["content"] for m in env.session["messages"]].count(ws.HANDOFF_UNANSWERED_MESSAGE) == 1
