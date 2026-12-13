"""VOTEBOT-90: a line that is only an internal field assignment is removed from the reply, and nothing else is.

Real reply text that mentions humans, support or "requires human review" must come out byte for byte; the same
rule runs on the whole reply (REST) and on the token stream (websocket), and the stream is not held back except
for a line that starts like a field name.
"""

from __future__ import annotations

import random
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from starlette.testclient import TestClient

from votebot.api.routes import websocket as ws
from votebot.api.schemas.chat import PageContext
from votebot.config import Settings
from votebot.core.agent import VoteBotAgent
from votebot.core.reply_filter import MAX_HOLD, ReplyFieldFilter, filter_reply
from votebot.core.retrieval import RetrievalResult
from votebot.services.llm import LLMResponse, StreamChunk

SUMMARY = "HB 1 would raise the minimum wage to $15 by 2028."
SUPPORT = "If you'd like to speak with a human, you can also reach out to support@digitaldemocracyproject.org."
FOOTER = "Sources: [HB 1 text](https://example.org/hb1)"
LEAK = f"{SUMMARY} {SUPPORT}\n\nrequires_human=true\n\n{FOOTER}"
CLEAN_LEAK = f"{SUMMARY} {SUPPORT}\n\n{FOOTER}"

UNTOUCHED = [
    SUPPORT,
    "A human can help at support@digitaldemocracyproject.org.",
    "This amendment requires human review before it can take effect.",
    "Requires human oversight of every automated decision, per section 4.",
    "Section 3 targets human trafficking and adds penalties for it.",
    "- Penalties for human trafficking\n- requires_human review of each claim\n- Funding",
    "The bot said \"requires_human=true\" earlier, which was a mistake.",
    "Set requires_human=true when needed.",
    "He wrote: requires_human = true and left.",
    "Confidence in the estimate is moderate, about 0.8 by the sponsor's count.",
    "Confidence: high",
    "confidence: 0.8",
    "Confidence: 85",
    "confidence=0.85",
    "a\nConfidence: 0.9\nb",
    "requires_human=maybe",
    "requires_human",
    "requires human: please check",
    "",
    "\n",
    "trailing newline kept\n",
    "no trailing newline",
    "line one\r\nline two\r\n",
    "> quoted line about a human\n",
]

LEAK_VARIANTS = [
    "requires_human=true",
    "requires_human = true",
    "Requires human: True",
    "REQUIRES_HUMAN=FALSE",
    "`requires_human=true`",
    "**requires_human=true**",
    "> requires_human=true",
    "- requires_human=true",
    "  requires_human=true  ",
    "requires_human=true.",
]


def stream(text: str, size: int) -> str:
    f = ReplyFieldFilter()
    out = "".join(f.feed(text[i : i + size]) for i in range(0, len(text), size))
    return out + f.flush()


class TestTheRule:
    def test_the_leak_shape_loses_only_the_field_line_and_keeps_the_footer(self):
        assert filter_reply(LEAK) == CLEAN_LEAK
        assert FOOTER in filter_reply(LEAK)

    @pytest.mark.parametrize("line", LEAK_VARIANTS)
    def test_variants_are_removed(self, line):
        assert filter_reply(f"{SUMMARY}\n\n{line}\n\n{FOOTER}") == f"{SUMMARY}\n\n{FOOTER}"
        assert filter_reply(f"{SUMMARY}\n{line}\n{FOOTER}") == f"{SUMMARY}\n{FOOTER}"
        assert filter_reply(f"{SUMMARY}\n{line}") == f"{SUMMARY}\n"  # last line, no newline after it
        assert filter_reply(line) == ""

    @pytest.mark.parametrize("text", UNTOUCHED)
    def test_real_text_comes_out_byte_for_byte(self, text):
        assert filter_reply(text) == text

    def test_a_field_line_inside_a_bullet_list_is_removed_but_its_neighbours_stay(self):
        assert filter_reply("- one\n- two\nrequires_human=true\n- three\n") == "- one\n- two\n- three\n"

    def test_only_the_whole_line_counts(self):
        text = f"{SUMMARY} requires_human=true is not shown."
        assert filter_reply(text) == text


class TestStreaming:
    @pytest.mark.parametrize("size", [1, 2, 3, 7, 1000])
    def test_any_token_split_gives_the_same_answer_as_the_whole_reply(self, size):
        for text in [LEAK, *UNTOUCHED, *(f"a\n{v}\nb" for v in LEAK_VARIANTS)]:
            assert stream(text, size) == filter_reply(text)

    def test_the_field_never_appears_mid_stream(self):
        f = ReplyFieldFilter()
        shown = ""
        for ch in LEAK:
            shown += f.feed(ch)
            assert "requires_human" not in shown  # not even a partial field name is on screen once the line is known
        shown += f.flush()
        assert shown == CLEAN_LEAK

    def test_first_words_are_not_delayed(self):
        f = ReplyFieldFilter()
        assert f.feed("HB") == "HB"
        assert f.feed(" 1 would") == " 1 would"

    def test_a_line_starting_like_the_name_waits_only_until_it_stops_matching(self):
        f = ReplyFieldFilter()
        assert f.feed("Requires") == ""  # a few characters held
        assert f.feed(" a") == "Requires a"  # released as soon as it cannot be the field
        f = ReplyFieldFilter()
        assert f.feed("requires_human = tr") == ""
        assert f.feed("ue\nnext") == "next"

    def test_a_long_line_is_never_held_beyond_the_cap(self):
        f = ReplyFieldFilter()
        text = "requires_human=" + "x" * (MAX_HOLD + 5)
        assert f.feed(text) == text

    def test_random_split_of_real_text_is_byte_identical(self):
        rng = random.Random(90)
        words = SUMMARY.split() + SUPPORT.split() + ["requires", "human", "confidence", "=", ":", "true", "0.9", "\n", "\n\n", "- ", "**"]
        for _ in range(300):
            text = "".join(rng.choice(words) + rng.choice([" ", "", "\n"]) for _ in range(rng.randint(0, 40)))
            # no whole line in this sample is a field line unless the generator made one: compare to the whole-reply form
            cut = rng.randint(1, 9)
            assert stream(text, cut) == filter_reply(text)

    def test_a_reply_without_a_field_line_is_unchanged_in_both_forms(self):
        rng = random.Random(7)
        words = SUMMARY.split() + SUPPORT.split() + ["Sources:", "human", "trafficking", "requires", "review"]
        for _ in range(300):
            text = ""
            for _ in range(rng.randint(0, 6)):
                text += " ".join(rng.choice(words) for _ in range(rng.randint(0, 25))) + rng.choice(["\n", "\n\n", ""])
            assert filter_reply(text) == text
            assert stream(text, rng.randint(1, 11)) == text


BILL = "a3f7c0d1-1111-4222-8333-444455556666"
PAGE = PageContext(type="bill", id="HB 1", jurisdiction="FL", session="2026", ocd_bill_id=BILL)


def _agent(pieces: list[str]) -> VoteBotAgent:
    agent = VoteBotAgent.__new__(VoteBotAgent)
    agent.settings = Settings(pinecone_index_name="ddp-knowledge-base", _env_file=None)
    agent.retrieval = SimpleNamespace(
        retrieve=AsyncMock(return_value=RetrievalResult(chunks=[], query_used="q", filters_applied={}, total_retrieved=0))
    )

    async def stream_(**kwargs):
        for p in pieces:
            yield StreamChunk(text=p)
        yield StreamChunk(text="", done=True)

    async def complete(**kwargs):
        return LLMResponse(content="".join(pieces), tokens_used=1, model="fake", web_citations=[])

    agent.llm = SimpleNamespace(stream=stream_, complete=complete)
    agent._should_use_bill_votes_tool = lambda *a, **k: False
    agent._perform_web_search = AsyncMock(return_value=[])
    agent._prefetch_bill_info = AsyncMock(return_value="")
    agent._prefetch_legislator_info = AsyncMock(return_value="")
    agent.logged = []
    agent._log_query = lambda **kw: agent.logged.append(kw["result"].response)
    return agent


def _pieces(text: str) -> list[str]:
    return [text[i : i + 5] for i in range(0, len(text), 5)]


class TestThroughTheAgent:
    async def test_streaming_agent_emits_filtered_text_and_logs_it(self):
        agent = _agent(_pieces(LEAK))
        chunks = [c async for c in agent.process_message_stream(message="summarize", session_id="s", page_context=PAGE)]
        assert "".join(c.text for c in chunks if not c.done) == CLEAN_LEAK
        assert agent.logged == [CLEAN_LEAK]

    async def test_streaming_agent_clean_reply_is_unchanged_chunk_for_chunk_when_nothing_is_held(self):
        pieces = ["It passed ", "80 to 30.", " Sources: x"]
        agent = _agent(pieces)
        chunks = [c async for c in agent.process_message_stream(message="vote", session_id="s", page_context=PAGE)]
        assert [c.text for c in chunks if not c.done] == pieces

    async def test_a_reply_that_ends_on_a_held_line_is_still_delivered(self):
        agent = _agent(["Done.\n", "Requires"])
        chunks = [c async for c in agent.process_message_stream(message="x", session_id="s", page_context=PAGE)]
        assert "".join(c.text for c in chunks if not c.done) == "Done.\nRequires"

    async def test_non_streaming_agent_returns_filtered_text(self):
        agent = _agent([LEAK])
        result = await agent.process_message(message="summarize", session_id="s", page_context=PAGE)
        assert result.response == CLEAN_LEAK

    def test_websocket_frames_and_stored_history_hold_the_filtered_text(self, monkeypatch):
        ws.sessions.clear()
        monkeypatch.setattr(ws, "VoteBotAgent", lambda: _agent(_pieces(LEAK)))
        monkeypatch.setattr(ws, "get_slack_service", lambda: SimpleNamespace(is_configured=False))
        monkeypatch.setattr(ws, "get_redis_store", lambda: SimpleNamespace(is_available=False))
        manager = ws.ConnectionManager()
        monkeypatch.setattr(ws, "manager", manager)
        app = FastAPI()
        app.include_router(ws.router)
        shown = ""
        with TestClient(app).websocket_connect("/ws/chat?session_id=s1") as conn:
            conn.receive_json()
            conn.send_json({"type": "user_message", "payload": {"message": "summarize this bill", "page_context": {
                "type": "bill", "id": "HB 1", "jurisdiction": "FL", "session": "2026", "ocd_bill_id": BILL}}})
            while True:
                frame = conn.receive_json()
                if frame["type"] == "stream_chunk":
                    shown += frame["payload"]["text"]
                if frame["type"] == "stream_end":
                    break
        assert shown == CLEAN_LEAK
        assert ws.sessions["s1"]["messages"][-1]["content"] == CLEAN_LEAK
