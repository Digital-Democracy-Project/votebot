"""VOTEBOT-120: when the bill's own text document returned no chunks, the model is told, next to the record.

Fakes only, no network. The stream tests run the real `process_message_stream`; the retrieval tests run the real
`RetrievalService.retrieve` against a fake store that applies Pinecone's filter semantics.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from tests.unit.test_agent_stream_votes_flag import BILL, PAGE
from tests.unit.test_agent_stream_votes_flag import _agent as _stream_agent
from tests.unit.test_ocd_bill_id_retrieval import _hit, _matches, _service
from votebot.api.schemas.chat import PageContext
from votebot.core import retrieval as retrieval_module
from votebot.core.retrieval import RetrievalResult
from votebot.services.bill_tool import NO_BILL_TEXT_LINE_TOOL_OFF, NO_BILL_TEXT_LINE_TOOL_ON
from votebot.services.llm import StreamChunk

RECORD = "## Bill Info (OpenStates)\nHouse vote 80-30"
ON_LINE = (
    "No text of this bill was retrieved from the knowledge base. get_bill part=text reads it; "
    "do not answer from other bills' text."
)
OFF_LINE = "No text of this bill was retrieved from the knowledge base; say you could not read its text."


async def _context_seen(text_chunks, tool_on, record=RECORD, page=PAGE):
    agent = _stream_agent(record)
    agent.settings.streaming_bill_tool_enabled = tool_on
    agent.bill_votes = SimpleNamespace()  # only handed to the tool object, never called
    agent.retrieval.retrieve = AsyncMock(
        return_value=RetrievalResult(
            chunks=[], query_used="q", filters_applied={}, total_retrieved=0, bill_text_chunks=text_chunks
        )
    )
    seen = {}

    async def stream(**kwargs):
        seen.update(kwargs)
        yield StreamChunk(text="ok", done=True)

    agent.llm = SimpleNamespace(stream=stream)
    _ = [c async for c in agent.process_message_stream(message="What does it say?", session_id="s1", page_context=page)]
    return seen["system_prompt"]


def test_the_two_lines_are_the_ticket_words():
    assert NO_BILL_TEXT_LINE_TOOL_ON == ON_LINE
    assert NO_BILL_TEXT_LINE_TOOL_OFF == OFF_LINE


class TestLineInTheContext:
    async def test_zero_chunks_tool_on_adds_the_on_line_right_after_the_record(self):
        prompt = await _context_seen(0, True)
        assert prompt.count(ON_LINE) == 1
        assert OFF_LINE not in prompt
        assert RECORD + "\n\n" + ON_LINE in prompt

    async def test_zero_chunks_tool_off_adds_the_off_line(self):
        prompt = await _context_seen(0, False)
        assert prompt.count(OFF_LINE) == 1
        assert "get_bill part=text" not in prompt

    async def test_zero_chunks_and_no_record_still_says_so(self):
        assert ON_LINE in await _context_seen(0, True, record="")

    @pytest.mark.parametrize("tool_on", [True, False])
    async def test_chunks_found_changes_nothing(self, tool_on):
        # differential: the same prompt as a retrieval that did not report a text count at all
        with_chunks = await _context_seen(3, tool_on)
        before = await _context_seen(None, tool_on)
        assert with_chunks == before
        assert "No text of this bill" not in with_chunks

    @pytest.mark.parametrize("tool_on", [True, False])
    async def test_retrieval_skipped_or_not_a_bill_adds_nothing(self, tool_on):
        general = PageContext(type="general")
        assert "No text of this bill" not in await _context_seen(None, tool_on, page=general)
        assert "No text of this bill" not in await _context_seen(None, tool_on)


class Capture:
    def __init__(self):
        self.lines = []

    def info(self, event, **kw):
        self.lines.append((event, kw))

    def warning(self, *a, **k):
        pass

    debug = error = warning


def _store_with(pool):
    return lambda f: [c for c in pool if _matches(c.metadata, f)]


async def _retrieve(pool, page):
    svc = _service(respond=_store_with(pool))
    cap = Capture()
    with patch.object(retrieval_module, "logger", cap):
        result = await svc.retrieve("What does section 9 say?", page)
    return result, cap


BILL_PAGE = PageContext(type="bill", ocd_bill_id=BILL)


class TestRetrievalCountAndLog:
    async def test_counts_only_the_bills_text_document_not_the_summary_query(self):
        # only `bill` summaries exist: the second query returns chunks, the text query none
        pool = [_hit("bill", ocd_bill_id=BILL)]
        result, cap = await _retrieve(pool, BILL_PAGE)
        assert result.bill_text_chunks == 0
        assert [c for c in result.chunks if c.metadata["document_type"] == "bill"]  # summaries do come back

    async def test_counts_text_chunks_found(self):
        pool = [_hit("bill-text", ocd_bill_id=BILL), _hit("bill", ocd_bill_id=BILL)]
        result, _ = await _retrieve(pool, BILL_PAGE)
        assert result.bill_text_chunks == 1

    async def test_log_line_has_count_and_document_id_and_no_text(self):
        result, cap = await _retrieve([_hit("bill", ocd_bill_id=BILL)], BILL_PAGE)
        lines = [kw for e, kw in cap.lines if e == "bill_text_retrieval"]
        assert len(lines) == 1
        assert set(lines[0]) == {"text_chunks_found", "document_id"}
        assert lines[0]["text_chunks_found"] == 0
        assert "content" not in str(lines[0])

    async def test_non_bill_page_has_no_count_and_no_log_line(self):
        result, cap = await _retrieve([], PageContext(type="legislator", id="x"))
        assert result.bill_text_chunks is None
        assert not [e for e, _ in cap.lines if e == "bill_text_retrieval"]
