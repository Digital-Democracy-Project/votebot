"""VOTEBOT-130: if Slack cannot start (bad token, Slack down), chat keeps working without the human handoff.

Stubs only: no Slack, no Redis, no model. The clock (`ws.time`) is a number the test sets.
"""

from __future__ import annotations

import logging
from types import SimpleNamespace

import pytest
from structlog.testing import capture_logs

from votebot.api.routes import websocket as ws

SECRET = "xoxb-SECRET-TOKEN-VALUE"


class FakeSocket:
    def __init__(self):
        self.frames: list[dict] = []

    async def accept(self):
        pass

    async def send_json(self, data):
        self.frames.append(data)


class FakeSlack:
    """is_configured is true; start() does what the test says (raise or succeed)."""

    is_configured = True

    def __init__(self):
        self.starts = 0
        self.fail = True
        self.threads = 0

    async def start(self, **_):
        self.starts += 1
        if self.fail:
            raise RuntimeError(f"invalid_auth for {SECRET}")

    async def create_handoff_thread(self, **_):
        self.threads += 1
        return "1700000000.000100"


class FakeRedis:
    is_available = False


@pytest.fixture
def env(monkeypatch):
    clock = [1000.0]
    slack = FakeSlack()
    ws.sessions.clear()
    ws.thread_to_session.clear()
    monkeypatch.setattr(ws, "time", SimpleNamespace(time=lambda: clock[0], monotonic=lambda: clock[0]))
    monkeypatch.setattr(ws, "get_slack_service", lambda: slack)
    monkeypatch.setattr(ws, "get_redis_store", lambda: FakeRedis())
    monkeypatch.setattr(ws, "manager", ws.ConnectionManager())
    return SimpleNamespace(clock=clock, slack=slack, manager=ws.manager)


async def test_start_raising_at_connect_keeps_chat_connecting(env):
    sock = FakeSocket()
    await env.manager.connect(sock, "s1")
    assert env.manager.active_connections["s1"] is sock
    assert env.slack.starts == 1
    assert env.manager.slack_failed and not env.manager._slack_started


async def test_construction_failure_keeps_chat_connecting(env, monkeypatch):
    def boom():
        raise ValueError("cannot build the Slack service")

    monkeypatch.setattr(ws, "get_slack_service", boom)
    await env.manager.connect(FakeSocket(), "s1")
    assert "s1" in env.manager.active_connections
    assert env.manager.slack_failed


async def test_back_off_then_retry_after_window(env):
    await env.manager.connect(FakeSocket(), "s1")
    env.clock[0] += ws.SLACK_START_RETRY_SECONDS - 1
    await env.manager.connect(FakeSocket(), "s2")
    assert env.slack.starts == 1  # inside the window: no retry
    env.clock[0] += 2
    await env.manager.connect(FakeSocket(), "s3")
    assert env.slack.starts == 2  # after the window: tried again


async def test_success_after_failure_clears_back_off(env):
    await env.manager.connect(FakeSocket(), "s1")
    env.slack.fail = False
    env.clock[0] += ws.SLACK_START_RETRY_SECONDS + 1
    await env.manager.connect(FakeSocket(), "s2")
    assert env.manager._slack_started and not env.manager.slack_failed
    await env.manager.connect(FakeSocket(), "s3")
    assert env.slack.starts == 2  # started: never started again


async def test_log_has_error_type_and_no_token(env, caplog):
    with capture_logs() as captured, caplog.at_level(logging.DEBUG):
        await env.manager.connect(FakeSocket(), "s1")
    errors = [e for e in captured if e["event"].startswith("Slack failed to start")]
    assert len(errors) == 1 and errors[0]["log_level"] == "error"
    assert errors[0]["error_type"] == "RuntimeError"
    assert SECRET not in repr(captured) and SECRET not in caplog.text


async def test_confirmed_handoff_after_failure_is_the_not_configured_path(env):
    await env.manager.connect(FakeSocket(), "s1")
    await env.manager.initiate_handoff("s1", "a person please", {"type": "general"})  # no exception
    assert env.slack.threads == 0
    assert not ws.sessions["s1"]["handoff_active"]


async def test_slack_failed_flag_follows_the_last_attempt(env):
    await env.manager.connect(FakeSocket(), "s1")
    assert env.manager.slack_failed  # the flag the offer and the handoff check
    env.slack.fail = False
    env.clock[0] += ws.SLACK_START_RETRY_SECONDS + 1
    await env.manager.connect(FakeSocket(), "s2")
    assert not env.manager.slack_failed
