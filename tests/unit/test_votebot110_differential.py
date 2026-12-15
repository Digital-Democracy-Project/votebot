"""VOTEBOT-110 (arm M reply reading): where no which-session question is pending, the websocket is what it was.

The golden `streaming_golden/arm_m_main.json` was recorded by `record()` (below) on origin/main at d6459aec, BEFORE
arm M existed: for a conversation with no pending question, every frame the voter receives after the connect frame, the message and
voter choice of every call the agent receives and the stored session fields. The same run on the current code must be equal, and the model reader must
not have been called.

Re-record only from code that predates arm M:  python tests/unit/test_votebot110_differential.py --record
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from votebot.api.routes import websocket as ws
from votebot.api.schemas.chat import ResponseMetadata
from votebot.core.agent import StreamChunkData

GOLDEN = Path(__file__).parent / "streaming_golden" / "arm_m_main.json"
MESSAGES = ["How do I get involved?", "2027", "What is the latest action on HJ 14 in Virginia?", "both"]


class FakeAgent:
    calls: list[dict] = []

    async def initial_bill_search(self, words, state):
        return []

    async def process_message_stream(self, **kwargs):
        FakeAgent.calls.append({"message": kwargs["message"], "voter_choice": kwargs.get("voter_choice")})
        yield StreamChunkData(text="An answer to: " + kwargs["message"])
        yield StreamChunkData(text="", done=True, citations=[],
                              metadata=ResponseMetadata(model="fake", tokens_used=1, retrieval_count=3, latency_ms=1))


class FakeRedis:
    is_available = True

    async def subscribe_agent_events(self, handler):
        return None

    async def load_session(self, session_id):
        return None

    async def save_session(self, session_id, session):
        return None


def record(monkeypatch=None) -> dict:
    """Run the no-pending conversation; return what the voter and the agent saw."""
    FakeAgent.calls = []
    ws.sessions.clear()
    patches = {
        "VoteBotAgent": FakeAgent,
        "get_slack_service": lambda: SimpleNamespace(is_configured=False),
        "get_redis_store": lambda: FakeRedis(),
        "manager": ws.ConnectionManager(),
    }
    saved = {k: getattr(ws, k) for k in patches}
    for k, v in patches.items():
        setattr(ws, k, v)
    import votebot.services.query_logger as query_logger

    saved_logger = query_logger.get_query_logger
    query_logger.get_query_logger = lambda: None
    try:
        app = FastAPI()
        app.include_router(ws.router)
        frames: list[list[dict]] = []
        with TestClient(app).websocket_connect("/ws/chat?session_id=sess-1234567890") as conn:
            conn.receive_json()
            for text in MESSAGES:
                conn.send_json({"type": "user_message", "payload": {"message": text, "page_context": {"type": "general"}}})
                got = []
                while True:
                    frame = conn.receive_json()
                    got.append(frame)
                    if frame["type"] in ("stream_end", "error"):
                        break
                frames.append(got)
        stored = ws.sessions["sess-1234567890"]
        return {
            "frames": frames,
            "agent_calls": [{"message": c["message"], "voter_choice": None if c["voter_choice"] is None else "set"} for c in FakeAgent.calls],
            "pending_choice": stored.get("pending_choice"),
            "chosen_entities": stored.get("chosen_entities"),
            "roles": [(m["role"], m["content"]) for m in stored["messages"]],
        }
    finally:
        for k, v in saved.items():
            setattr(ws, k, v)
        query_logger.get_query_logger = saved_logger


class TestNothingPendingIsUnchanged:
    def test_the_golden_was_recorded_before_arm_m_existed(self):
        assert json.loads(GOLDEN.read_text())["agent_calls"][0]["message"] == MESSAGES[0]

    def test_the_conversation_is_byte_identical_and_the_model_reader_is_never_called(self):
        calls = []

        async def reader(instructions, request, ids):
            calls.append(1)
            return "none"

        def picker():
            return reader

        saved = ws._reply_picker
        ws._reply_picker = picker
        try:
            now = _normal(record())
        finally:
            ws._reply_picker = saved
        assert now == json.loads(GOLDEN.read_text())
        assert calls == []


def _normal(data: dict) -> dict:
    return json.loads(json.dumps(data))


if __name__ == "__main__":
    if "--record" in sys.argv:
        GOLDEN.write_text(json.dumps(_normal(record()), indent=1, sort_keys=True) + "\n")
        print("recorded", GOLDEN)
