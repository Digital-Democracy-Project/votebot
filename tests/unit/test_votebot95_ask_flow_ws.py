"""VOTEBOT-95: the which-session conversation over the websocket (acceptance 3, 10, 13 to 16, 18, 21 to 25, 28).

A fake agent stands in for VoteBotAgent: it asks the which-session question when it is not given a choice, answers
otherwise, and records every call. No model, no network."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from votebot.api.routes import websocket as ws
from votebot.api.schemas.chat import ResponseMetadata
from votebot.core.agent import StreamChunkData
from votebot.utils.bill_choice import EXHAUSTED_TEXT, BillCandidate, build_question

VA26 = BillCandidate("ocd-bill/va26", "HJ 14", "VA", "2026", "Title")
VA27 = BillCandidate("ocd-bill/va27", "HJ 14", "VA", "2027", "Title")
SESSIONS = {"2026": {"name": "2026 Regular Session"}, "2027": {"name": "2027 Regular Session"}}
ORIGINAL = "What is the latest action on HJ 14 in Virginia?"


class FakeAgent:
    calls: list[dict] = []
    searches: list[tuple[str, str]] = []
    search_result: list[BillCandidate] = []

    async def initial_bill_search(self, words, state):
        FakeAgent.searches.append((words, state))
        return FakeAgent.search_result

    async def process_message_stream(self, **kwargs):
        FakeAgent.calls.append(kwargs)
        if "HJ 14" in kwargs["message"] and kwargs.get("voter_choice") is None:
            text, pending = build_question("VA", "HJ 14", [VA26, VA27], SESSIONS)
            pending["original_message"] = kwargs["message"]
            yield StreamChunkData(text=text)
            yield StreamChunkData(text="", done=True, citations=[], pending_choice=pending,
                                  metadata=ResponseMetadata(model="fixed", tokens_used=0, retrieval_count=0, latency_ms=1))
            return
        yield StreamChunkData(text="An answer.")
        yield StreamChunkData(text="", done=True, citations=[],
                              metadata=ResponseMetadata(model="fake", tokens_used=1, retrieval_count=3, latency_ms=1))


class FakeRedis:
    is_available = True

    def __init__(self):
        self.saved = {}

    async def subscribe_agent_events(self, handler):
        return None

    async def load_session(self, session_id):
        saved = self.saved.get(session_id)
        return json.loads(json.dumps(saved)) if saved else None

    async def save_session(self, session_id, session):
        self.saved[session_id] = json.loads(json.dumps(session))


@pytest.fixture
def client(monkeypatch):
    FakeAgent.calls, FakeAgent.searches, FakeAgent.search_result = [], [], []
    ws.sessions.clear()
    redis = FakeRedis()
    monkeypatch.setattr(ws, "VoteBotAgent", FakeAgent)
    monkeypatch.setattr(ws, "get_slack_service", lambda: SimpleNamespace(is_configured=False))
    monkeypatch.setattr(ws, "get_redis_store", lambda: redis)
    monkeypatch.setattr(ws, "manager", ws.ConnectionManager())
    import votebot.services.query_logger as query_logger

    monkeypatch.setattr(query_logger, "get_query_logger", lambda: None)
    app = FastAPI()
    app.include_router(ws.router)
    test_client = TestClient(app)
    test_client.redis = redis
    return test_client


def say(conn, text, page=None):
    conn.send_json({"type": "user_message", "payload": {"message": text, "page_context": page or {"type": "general"}}})
    frames = []
    while True:
        frame = conn.receive_json()
        frames.append(frame)
        if frame["type"] in ("stream_end", "error"):
            return frames


def reply_text(frames):
    return "".join(f["payload"]["text"] for f in frames if f["type"] == "stream_chunk")


def connect(client):
    conn = client.websocket_connect("/ws/chat?session_id=sess-1234567890")
    return conn


def session():
    return ws.sessions["sess-1234567890"]


def asked(conn):
    frames = say(conn, ORIGINAL)
    assert "exists in more than one session" in reply_text(frames)
    return frames


class TestQuestionAndChoice:
    def test_the_question_is_stored_with_the_original_and_is_never_scored_as_an_answer(self, client):
        with connect(client) as conn:
            conn.receive_json()
            frames = asked(conn)
            end = frames[-1]["payload"]
            assert end["requires_human"] is False and end["citations"] == []
            pending = session()["pending_choice"]
            assert pending["kind"] == "bill_session" and pending["original_message"] == ORIGINAL and len(pending["candidates"]) == 2
            assert session()["messages"][-1]["role"] == "assistant" and "more than one session" in session()["messages"][-1]["content"]

    @pytest.mark.parametrize("answer,code", [("2027", "2027"), ("the 2026 one", "2026"), ("second", "2027")])
    def test_a_choice_answers_the_original_question_about_that_session(self, client, answer, code):  # acceptance 10
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            frames = say(conn, answer)
            assert reply_text(frames) == "An answer."
            call = FakeAgent.calls[-1]
            assert call["message"] == ORIGINAL and call["voter_choice"].fresh and call["voter_choice"].candidate.session_code == code
            assert session()["pending_choice"] is None and session()["chosen_entities"]["bill_session"]["session_code"] == code
            assert any(m["role"] == "user" and m["content"] == answer for m in session()["messages"])  # typed words kept as typed
            assert FakeAgent.searches == []

    def test_a_followup_about_the_same_bill_reuses_the_choice_and_another_bill_drops_it(self, client):  # acceptance 16
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            say(conn, "2027")
            say(conn, "And who sponsored HJ 14 in Virginia?")
            call = FakeAgent.calls[-1]
            assert call["voter_choice"] is not None and not call["voter_choice"].fresh
            say(conn, "What about HB 7 in Virginia?")
            assert FakeAgent.calls[-1]["voter_choice"] is None and session()["chosen_entities"] is None

    def test_a_followup_about_the_same_digits_with_another_prefix_drops_the_choice(self, client):
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            say(conn, "2027")
            say(conn, "And what about HB 14 in Virginia?")
            assert FakeAgent.calls[-1]["voter_choice"] is None and session()["chosen_entities"] is None

    def test_a_page_change_drops_the_question_and_the_choice(self, client):  # acceptance 15
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            conn.send_json({"type": "context_update", "payload": {"page_context": {"type": "general"}}})
            say(conn, "2027")  # now just a message
            assert FakeAgent.calls[-1]["message"] == "2027" and FakeAgent.calls[-1]["voter_choice"] is None

    def test_a_new_question_drops_the_flow_and_the_old_question_is_not_answered(self, client):  # acceptance 14
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            say(conn, "Who is the sponsor of HB 7 in Virginia?")
            assert FakeAgent.calls[-1]["message"] == "Who is the sponsor of HB 7 in Virginia?"
            assert FakeAgent.calls[-1]["voter_choice"] is None and session()["pending_choice"] is None

    def test_a_long_message_that_matches_nothing_is_a_new_message(self, client):  # acceptance 15
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            say(conn, "Actually, how are the scorecards made for each legislator?")
            assert FakeAgent.calls[-1]["voter_choice"] is None and session()["pending_choice"] is None

    def test_the_question_survives_a_reconnect_through_the_session_store(self, client):  # acceptance 18
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
        stored = client.redis.saved["sess-1234567890"]
        assert stored["pending_choice"]["original_message"] == ORIGINAL and stored["pending_choice"]["asked_at"] == 1
        ws.sessions.clear()  # another worker, or a restart: only the store remembers
        with connect(client) as conn:
            conn.receive_json()
            conn.receive_json()  # session_restored
            say(conn, "2027")
        assert FakeAgent.calls[-1]["message"] == ORIGINAL and FakeAgent.calls[-1]["voter_choice"].candidate.session_code == "2027"
        assert client.redis.saved["sess-1234567890"]["chosen_entities"]["bill_session"]["session_code"] == "2027"


class TestUnclearReply:
    def test_an_unclear_reply_runs_one_search_and_shows_the_list_without_answering(self, client):  # acceptance 21
        FakeAgent.search_result = [BillCandidate("ocd-bill/h1", "HJ 14", "VA", "2025", "An earlier one")]
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            calls_before = len(FakeAgent.calls)
            frames = say(conn, "both")
            text = reply_text(frames)
            assert FakeAgent.searches == [("both", "VA")] and len(FakeAgent.calls) == calls_before
            assert "I found one match" in text and "session 2025" in text
            assert session()["pending_choice"]["stage"] == "list" and session()["pending_choice"]["round"] == 1

    def test_a_pick_from_the_list_is_the_bill_and_the_original_is_answered(self, client):  # acceptance 22
        FakeAgent.search_result = [BillCandidate("ocd-bill/h1", "HJ 14", "VA", "2025", "A"),
                                   BillCandidate("ocd-bill/h2", "HB 99", "VA", "2027", "B")]
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            say(conn, "i dunno")
            say(conn, "2")
            call = FakeAgent.calls[-1]
            assert call["message"] == ORIGINAL and call["voter_choice"].candidate.gov_id == "HB 99"
            assert session()["pending_choice"] is None

    def test_a_search_that_finds_nothing_lists_the_stored_candidates(self, client):  # acceptance 23
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            text = reply_text(say(conn, "both"))
            assert "session 2026" in text and "session 2027" in text and "Here is what I found" in text

    def test_second_unclear_repeats_without_a_search_and_third_stops(self, client):  # acceptance 24
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            calls_before = len(FakeAgent.calls)
            say(conn, "both")
            second = reply_text(say(conn, "hmm"))
            assert "I did not catch which one" in second and len(FakeAgent.searches) == 1
            third = reply_text(say(conn, "no idea"))
            assert third == EXHAUSTED_TEXT and session()["pending_choice"] is None
            assert len(FakeAgent.calls) == calls_before and len(FakeAgent.searches) == 1  # never answered, one search
            say(conn, "How do I get involved?")  # the next message is a new message
            assert FakeAgent.calls[-1]["message"] == "How do I get involved?"

    def test_the_list_stage_survives_a_reconnect(self, client):  # acceptance 28
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            say(conn, "both")
        stored = client.redis.saved["sess-1234567890"]["pending_choice"]
        assert stored["stage"] == "list" and len(stored["hits"]) == 2
        ws.sessions.clear()
        with connect(client) as conn:
            conn.receive_json()
            conn.receive_json()
            assert "I did not catch which one" in reply_text(say(conn, "hmm"))
            assert len(FakeAgent.searches) == 1


class TestReconnectKeepsTheFlow:
    """Acceptance 28 (and 18), step C gap C-28: the list stage AND the repeated-list stage survive a reconnect, with the
    round and the candidates, and the next message continues the flow (a pick answers the original; a third unclear
    reply stops)."""

    def _reconnect(self, client):
        ws.sessions.clear()  # another worker, or a restart: only the store remembers
        return connect(client)

    def test_list_stage_keeps_stage_round_and_candidates_and_a_pick_after_it_answers_the_original(self, client):
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            say(conn, "both")
        stored = client.redis.saved["sess-1234567890"]["pending_choice"]
        assert (stored["stage"], stored["round"]) == ("list", 1)
        assert [h["ocd_bill_id"] for h in stored["hits"]] == ["ocd-bill/va26", "ocd-bill/va27"]
        assert stored["original_message"] == ORIGINAL
        with self._reconnect(client) as conn:
            conn.receive_json()
            conn.receive_json()  # session_restored
            assert reply_text(say(conn, "2")) == "An answer."
        call = FakeAgent.calls[-1]
        assert call["message"] == ORIGINAL and call["voter_choice"].candidate.session_code == "2027"
        assert client.redis.saved["sess-1234567890"]["pending_choice"] is None

    def test_repeated_list_stage_keeps_round_two_and_the_third_unclear_reply_stops_after_it(self, client):
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            say(conn, "both")
            say(conn, "hmm")  # the repeated list
        stored = client.redis.saved["sess-1234567890"]["pending_choice"]
        assert (stored["stage"], stored["round"]) == ("list", 2)
        assert len(stored["hits"]) == 2
        calls_before = len(FakeAgent.calls)
        with self._reconnect(client) as conn:
            conn.receive_json()
            conn.receive_json()
            assert reply_text(say(conn, "no idea")) == EXHAUSTED_TEXT
        assert session()["pending_choice"] is None
        assert len(FakeAgent.calls) == calls_before and len(FakeAgent.searches) == 1  # nothing answered, no new search

    def test_repeated_list_stage_still_takes_a_pick_after_a_reconnect(self, client):
        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            say(conn, "both")
            say(conn, "hmm")
        with self._reconnect(client) as conn:
            conn.receive_json()
            conn.receive_json()
            say(conn, "the first one")
        call = FakeAgent.calls[-1]
        assert call["message"] == ORIGINAL and call["voter_choice"].candidate.session_code == "2026"


class TestStoredSessionToleratesUnknownKeys:
    """Acceptance 20, step C gap C-20 (rollback compatibility): this is unknown-key TOLERANCE coverage of the current
    loader, NOT a run of the old release (that evidence is the manual check below). The previous code (fd73c0b3) has the SAME
    `RedisStore.load_session` (no diff in that file between fd73c0b3 and this branch) and reads a session only through
    named keys (`messages`, `page_context`, `handoff_active`, ...). It was checked MANUALLY against a scratch checkout of
    fd73c0b3 (command and output are in the PR body); a test cannot import the old loader and stay stable, so this pins
    the property on the CURRENT loader: a stored session with extra keys (the new `pending_choice` with its `stage`,
    `round` and `hits`, `chosen_entities`, and one key nothing knows) loads whole, and a normal message after a
    reconnect is answered when the stored session holds keys this code does not know (the new keys themselves are read by
    THIS code as the flow, tests above; the old code ignores them, manual check)."""

    EXTRA = {
        "pending_choice": {"kind": "bill_session", "stage": "list", "round": 2, "hits": [], "candidates": [],
                           "original_message": "x", "asked_at": 1},
        "chosen_entities": {"bill_session": {"ocd_bill_id": "o", "gov_id": "HJ 14", "jurisdiction": "VA", "session_code": "2027"}},
        "a_key_from_a_later_release": {"anything": [1, 2]},
    }

    async def test_the_store_loader_returns_a_session_with_unknown_keys_whole(self):
        from votebot.services import redis_store as rs

        raw = json.dumps({"revision": 3, "messages": [], "page_context": {"type": "general"}, **self.EXTRA})

        class FakeClient:
            async def get(self, key):
                return raw

        store = rs.RedisStore()
        store._client = FakeClient()
        loaded = await store.load_session("sess-1234567890")
        assert loaded == json.loads(raw)

    def test_a_normal_message_after_a_reconnect_is_answered_with_the_extra_keys_in_the_stored_session(self, client):
        client.redis.saved["sess-1234567890"] = {
            "revision": 3, "created_at": 1.0, "handoff_active": False, "slack_thread_ts": None,
            "page_context": {"type": "general"}, "session_message_counter": 1,
            "a_key_from_a_later_release": {"anything": [1, 2]}, "another_unknown": "x",
        }
        client.redis.saved["sess-1234567890"]["messages"] = [{"role": "user", "content": "hi", "timestamp": 1.0}]
        with connect(client) as conn:
            conn.receive_json()
            conn.receive_json()  # session_restored
            assert reply_text(say(conn, "How do I get involved?")) == "An answer."
        assert FakeAgent.calls[-1]["message"] == "How do I get involved?"


class TestLogVocabulary:
    def test_a_reply_that_is_a_new_message_logs_new_message(self, client):  # acceptance 19 (the plan's word)
        from structlog.testing import capture_logs

        with connect(client) as conn:
            conn.receive_json()
            asked(conn)
            with capture_logs() as logs:
                say(conn, "Who is the sponsor of HB 7 in Virginia?")
        outcomes = [e["ask_outcome"] for e in logs if e.get("event") == "bill_resolution"]
        assert outcomes == ["new_message"]
