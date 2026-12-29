"""VOTEBOT-16: the /ws/chat protocol, exercised the way the widget uses it.

Nothing here touches OpenAI, Pinecone, Redis or Slack: the agent is replaced by a fake that yields
the same `StreamChunkData` shapes, and Slack/Redis are stubbed out. The unit under test is the
route: session handshake, streaming frames, `context_update`, `ping`, validation, and how the
page context reaches the agent.
"""

from __future__ import annotations

import concurrent.futures
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from pinecone.errors.exceptions import RateLimitError
from starlette.testclient import TestClient
from tenacity import RetryError

from votebot.api.routes import websocket as ws
from votebot.api.schemas.chat import Citation, ResponseMetadata
from votebot.core.agent import StreamChunkData

BILL = "a3f7c0d1-1111-4222-8333-444455556666"


DEFAULT_CITATIONS = [
    Citation(
        source="OpenStates archive",
        document_id=f"bill-text:{BILL}:11",
        excerpt="Section 1 ...",
        url="https://example.test/hb1",
        relevance_score=0.9,
    )
]


def _slack_on():
    """A Slack service that says it is set up (and starts and does nothing)."""

    async def start(**_):
        return None

    return SimpleNamespace(is_configured=True, start=start)


class FakeAgent:
    """Stands in for VoteBotAgent: records what it was given and streams a canned answer."""

    calls: list[dict] = []
    answer = ["The bill ", "does X."]
    citations = DEFAULT_CITATIONS
    fail = False
    votes_tool_used = False
    cached = False  # a saved quick-action answer: no retrieval ran
    responder = None  # message -> (answer chunks, bill_votes_tool_used), to answer per question

    async def process_message_stream(self, **kwargs):
        FakeAgent.calls.append(kwargs)
        if FakeAgent.fail:
            raise FakeAgent.fail if isinstance(FakeAgent.fail, BaseException) else RuntimeError("boom")
        answer, tool_used = (
            FakeAgent.responder(kwargs["message"]) if FakeAgent.responder else (FakeAgent.answer, FakeAgent.votes_tool_used)
        )
        for text in answer:
            yield StreamChunkData(text=text)
        yield StreamChunkData(
            text="",
            done=True,
            citations=FakeAgent.citations,
            metadata=ResponseMetadata(
                model="fake", tokens_used=1, retrieval_count=0 if FakeAgent.cached else 3, latency_ms=1,
                bill_votes_tool_used=tool_used, cached=FakeAgent.cached,
            ),
        )


@pytest.fixture
def client(monkeypatch):
    FakeAgent.calls = []
    FakeAgent.fail = False
    FakeAgent.citations = DEFAULT_CITATIONS
    FakeAgent.votes_tool_used, FakeAgent.responder, FakeAgent.cached = False, None, False
    ws.sessions.clear()
    monkeypatch.setattr(ws, "VoteBotAgent", FakeAgent)
    monkeypatch.setattr(ws, "get_slack_service", lambda: SimpleNamespace(is_configured=False))
    monkeypatch.setattr(ws, "get_redis_store", lambda: SimpleNamespace(is_available=False))
    monkeypatch.setattr(ws, "manager", ws.ConnectionManager())
    try:  # the JSONL query logger is not under test; keep it from writing files
        import votebot.services.query_logger as query_logger

        monkeypatch.setattr(query_logger, "get_query_logger", lambda: None)
    except ImportError:  # aiofiles not installed: the route already skips logging
        pass
    app = FastAPI()
    app.include_router(ws.router)
    return TestClient(app)


def _user_message(text: str, page_context: dict | None = None, **extra) -> dict:
    payload = {"message": text, **extra}
    if page_context is not None:
        payload["page_context"] = page_context
    return {"type": "user_message", "payload": payload}


def _read_until(conn, wanted: str) -> list[dict]:
    """Frames up to and including the first `wanted` one."""
    frames = []
    while True:
        frame = conn.receive_json()
        frames.append(frame)
        if frame["type"] == wanted:
            return frames


class TestHandshake:
    def test_a_new_connection_gets_session_info_and_the_given_id(self, client):
        with client.websocket_connect("/ws/chat?session_id=abc123def456") as conn:
            assert conn.receive_json() == {
                "type": "session_info",
                "payload": {"session_id": "abc123def456", "restored": False},
            }

    def test_a_session_id_is_generated_when_none_is_given(self, client):
        with client.websocket_connect("/ws/chat") as conn:
            info = conn.receive_json()
        assert info["type"] == "session_info" and len(info["payload"]["session_id"]) == 12

    def test_reconnecting_restores_the_history(self, client):
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json(_user_message("hello"))
            _read_until(conn, "stream_end")
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            info = conn.receive_json()
            restored = conn.receive_json()
        assert info["payload"]["restored"] is True
        assert restored["type"] == "session_restored"
        assert [(m["role"], m["content"]) for m in restored["payload"]["messages"]] == [
            ("user", "hello"),
            ("assistant", "The bill does X."),
        ]


class TestStreaming:
    def test_a_message_streams_start_chunks_and_an_end_with_citations_and_confidence(self, client):
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json(_user_message("What does this bill do?"))
            frames = _read_until(conn, "stream_end")

        assert [f["type"] for f in frames] == ["stream_start", "stream_chunk", "stream_chunk", "stream_end"]
        assert "".join(f["payload"]["text"] for f in frames if f["type"] == "stream_chunk") == "The bill does X."
        end = frames[-1]["payload"]
        assert end["citations"] == [
            {
                "source": "OpenStates archive",
                "document_id": f"bill-text:{BILL}:11",
                "excerpt": "Section 1 ...",
                "url": "https://example.test/hb1",
                "relevance_score": 0.9,
            }
        ]
        assert 0.5 < end["confidence"] <= 1.0  # retrieved docs + a citation raise it above the base
        assert end["requires_human"] is False
        assert end["bill_votes_tool_used"] is False

    def test_stream_end_reports_when_the_live_votes_tool_answered(self, client):
        FakeAgent.votes_tool_used = True
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json(_user_message("How did the vote go?"))
            end = _read_until(conn, "stream_end")[-1]["payload"]
        assert end["bill_votes_tool_used"] is True

    def test_a_saved_button_answer_is_scored_as_the_agent_logs_it_not_as_a_fresh_one_with_no_retrieval(self, client):
        # VOTEBOT-15: the second Summary click came back at 0.595 on the wire (0.795 fresh) though the agent logged 0.9
        from votebot.core.agent import CACHED_ANSWER_CONFIDENCE

        FakeAgent.cached = True
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json(_user_message("Summarize this bill"))
            end = _read_until(conn, "stream_end")[-1]["payload"]
        assert end["confidence"] == CACHED_ANSWER_CONFIDENCE

    def test_a_fresh_answer_keeps_the_computed_confidence(self, client):
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json(_user_message("What does this bill do?"))
            end = _read_until(conn, "stream_end")[-1]["payload"]
        # the computed value, exactly as before: 0.5 base + 0.2 retrieved + citation boosts, nothing from the cached branch
        assert end["confidence"] == ws.calculate_confidence("The bill does X.", 3, end["citations"])
        assert end["confidence"] != 0.9

    def test_an_agent_failure_is_reported_as_a_processing_error(self, client):
        FakeAgent.fail = True
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json(_user_message("What does this bill do?"))
            frames = _read_until(conn, "error")
        assert [f["type"] for f in frames] == ["stream_start", "error"]
        assert frames[-1]["payload"]["code"] == "processing_error"
        assert frames[-1]["payload"]["message"] == "Sorry, I encountered an error processing your message. Please try again."

    def test_a_refusing_dependency_is_reported_as_service_unavailable(self, client):
        # what the 11-26 chat saw: Pinecone's monthly read limit, after tenacity's retries (VOTEBOT-77, VOTEBOT-79)
        attempt: concurrent.futures.Future = concurrent.futures.Future()
        attempt.set_exception(RateLimitError("egress limit", status_code=429))
        FakeAgent.fail = RetryError(attempt)
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json(_user_message("What does this bill do?"))
            frames = _read_until(conn, "error")
        assert [f["type"] for f in frames] == ["stream_start", "error"]
        assert frames[-1]["payload"] == {"code": "service_unavailable", "message": ws.SERVICE_UNAVAILABLE_MESSAGE}
        assert "error" not in ws.SERVICE_UNAVAILABLE_MESSAGE.lower() and "processing" not in ws.SERVICE_UNAVAILABLE_MESSAGE.lower()

    def test_the_session_keeps_working_after_a_service_unavailable_error(self, client):
        FakeAgent.fail = ConnectionError("refused")
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json(_user_message("first"))
            _read_until(conn, "error")
            FakeAgent.fail = False
            conn.send_json(_user_message("second"))
            frames = _read_until(conn, "stream_end")
        assert frames[-1]["type"] == "stream_end"


class TestValidationAndPing:
    @pytest.mark.parametrize("text", ["", "   ", "\n"])
    def test_an_empty_message_is_rejected_without_calling_the_agent(self, client, text):
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json(_user_message(text))
            error = conn.receive_json()
        assert error == {"type": "error", "payload": {"code": "empty_message", "message": "Message cannot be empty"}}
        assert FakeAgent.calls == []

    def test_ping_gets_pong(self, client):
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json({"type": "ping"})
            assert conn.receive_json() == {"type": "pong"}

    def test_an_unknown_message_type_is_ignored_and_the_connection_stays_up(self, client):
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json({"type": "nonsense"})
            conn.send_json({"type": "ping"})
            assert conn.receive_json() == {"type": "pong"}


class TestPageContext:
    def test_a_ddp_next_bill_context_reaches_the_agent_intact(self, client):
        context = {
            "type": "bill",
            "id": "HB 219",
            "jurisdiction": "FL",
            "session": "2026",
            "ocd_bill_id": BILL,
            "url": "https://example.test/bill/FL/2026/HB%20219",
        }
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json(_user_message("What does this bill do?", context))
            _read_until(conn, "stream_end")

        page = FakeAgent.calls[0]["page_context"]
        assert (page.type, page.id, page.jurisdiction, page.session, page.ocd_bill_id) == (
            "bill", "HB 219", "FL", "2026", BILL,
        )

    def test_session_code_is_accepted_for_the_session(self, client):
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json(_user_message("hi", {"type": "bill", "session-code": "119"}))
            _read_until(conn, "stream_end")
        assert FakeAgent.calls[0]["page_context"].session == "119"

    def test_history_is_passed_to_the_agent_without_the_current_message(self, client):
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json(_user_message("first"))
            _read_until(conn, "stream_end")
            conn.send_json(_user_message("second"))
            _read_until(conn, "stream_end")
        assert [m["content"] for m in FakeAgent.calls[1]["conversation_history"]] == ["first", "The bill does X."]


class TestContextUpdate:
    def test_a_context_update_injects_a_system_note_naming_the_new_page(self, client):
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json({"type": "context_update", "payload": {"page_context": {"type": "bill", "title": "HB 7"}}})
            conn.send_json({"type": "ping"})  # a reply proves the update was handled before it
            assert conn.receive_json() == {"type": "pong"}

        history = ws.sessions["s1"]["messages"]
        assert history[-1]["role"] == "system"
        assert "new bill page: HB 7" in history[-1]["content"]
        assert ws.sessions["s1"]["page_context"] == {"type": "bill", "title": "HB 7"}

    def test_the_note_reaches_the_agent_on_the_next_message(self, client):
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json({"type": "context_update", "payload": {"page_context": {"type": "bill", "title": "HB 7"}}})
            conn.send_json(_user_message("what is this?", {"type": "bill", "title": "HB 7"}))
            _read_until(conn, "stream_end")
        history = FakeAgent.calls[0]["conversation_history"]
        assert any(m["role"] == "system" and "HB 7" in m["content"] for m in history)

    def test_navigating_to_a_general_page_says_so(self, client):
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json({"type": "context_update", "payload": {"page_context": {"type": "general"}}})
            conn.send_json({"type": "ping"})
            conn.receive_json()
        assert "general page" in ws.sessions["s1"]["messages"][-1]["content"]


class TestHandoffTrigger:
    def test_asking_for_a_human_sets_requires_human(self, client, monkeypatch):
        monkeypatch.setattr(ws, "get_slack_service", lambda: _slack_on())  # VOTEBOT-126
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json(_user_message("I want to speak to a human"))
            frames = _read_until(conn, "stream_end")
        assert frames[-1]["payload"]["requires_human"] is True


class TestHumanOfferNeedsSlack:
    """VOTEBOT-126: the "talk to a human" offer (`requires_human`) is made only when Slack can take the handoff."""

    ASKS = ["can I talk to a person please", "this is useless"]  # an explicit request, a frustration phrase

    def _end(self, client, text):
        with client.websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json(_user_message(text))
            return _read_until(conn, "stream_end")[-1]["payload"]

    @pytest.mark.parametrize("text", ASKS)
    def test_slack_not_configured_offers_no_human(self, client, text):
        assert self._end(client, text)["requires_human"] is False

    @pytest.mark.parametrize("text", ASKS)
    def test_slack_configured_offers_a_human(self, client, monkeypatch, text):
        monkeypatch.setattr(ws, "get_slack_service", lambda: _slack_on())
        assert self._end(client, text)["requires_human"] is True

    def test_no_offer_is_stored_for_confirmation_when_slack_is_off(self, client):
        self._end(client, "can I talk to a person please")
        assert not ws.sessions["s1"].get("pending_handoff_message")

    @pytest.mark.parametrize("text", ASKS)
    def test_slack_that_failed_to_start_offers_no_human_and_chat_works(self, client, monkeypatch, text):
        """VOTEBOT-130: Slack is set up but its start raises: the chat still connects and answers, with no human offer."""

        async def start(**_):
            raise RuntimeError("invalid_auth")

        monkeypatch.setattr(ws, "get_slack_service", lambda: SimpleNamespace(is_configured=True, start=start))
        payload = self._end(client, text)
        assert payload["requires_human"] is False

    @pytest.mark.parametrize("text", ASKS)
    def test_slack_that_cannot_be_built_is_not_asked_again_by_a_human_request(self, client, monkeypatch, text):
        """VOTEBOT-130 (pm-review): construction raises at connect; the later human request must not build it again."""
        builds = []

        def boom():
            builds.append(1)
            raise ValueError("cannot build the Slack service")

        monkeypatch.setattr(ws, "get_slack_service", boom)
        payload = self._end(client, text)
        assert payload["requires_human"] is False
        assert len(builds) == 1  # the connect attempt only
