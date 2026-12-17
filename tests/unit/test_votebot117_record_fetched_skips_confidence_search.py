"""VOTEBOT-117: a fetched bill record answers before low retrieval confidence starts a web search.

Only the low-confidence trigger is skipped. Current-events and dispute triggers, the no-record case and the
legislator/organization thresholds are unchanged.
"""

from types import SimpleNamespace

import pytest

from tests.unit.test_agent_stream_votes_flag import PAGE
from tests.unit.test_agent_stream_votes_flag import _agent as _stream_agent
from votebot.core.agent import VoteBotAgent
from votebot.services.llm import StreamChunk


def _agent():
    a = SimpleNamespace(
        settings=SimpleNamespace(
            web_search_enabled=True,
            web_search_confidence_threshold=0.5,
            web_search_legislator_confidence_threshold=0.7,
            web_search_organization_confidence_threshold=0.7,
        )
    )
    a._is_current_events_query = lambda m: VoteBotAgent._is_current_events_query(a, m)
    a._is_dispute_or_correction = lambda m: VoteBotAgent._is_dispute_or_correction(a, m)
    return a


def _use(conf, page="bill", message="Who sponsors this bill?", record_fetched=False):
    return VoteBotAgent._should_use_web_search(_agent(), conf, page, message, record_fetched=record_fetched)


def test_record_fetched_and_low_confidence_does_not_search():
    assert _use(0.4, record_fetched=True) is False


def test_no_record_and_low_confidence_searches():
    assert _use(0.4, record_fetched=False) is True


def test_default_is_no_record():
    assert VoteBotAgent._should_use_web_search(_agent(), 0.4, "bill", "Who sponsors this bill?") is True


def test_record_fetched_and_high_confidence_does_not_search():
    assert _use(0.9, record_fetched=True) is False


def test_record_fetched_current_events_still_searches():
    assert _use(0.4, message="Any news on this bill this week?", record_fetched=True) is True


def test_record_fetched_dispute_still_searches():
    assert _use(0.9, message="That's wrong, check again", record_fetched=True) is True


@pytest.mark.parametrize("page", ["legislator", "organization"])
def test_legislator_and_organization_thresholds_unchanged(page):
    assert _use(0.6, page=page) is True      # 0.6 < 0.7
    assert _use(0.6, page="bill") is False   # 0.6 >= 0.5
    assert _use(0.8, page=page) is False


def test_search_disabled_never_searches():
    a = _agent()
    a.settings.web_search_enabled = False
    assert VoteBotAgent._should_use_web_search(a, 0.1, "bill", "x", record_fetched=False) is False


# The streamed reply's call site: the real process_message_stream, only the lookups and the model are stubbed.


async def _enable_web_search_seen(prefetch_returns: str) -> bool:
    agent = _stream_agent(prefetch_returns)
    seen = {}

    async def stream(**kwargs):
        seen.update(kwargs)
        yield StreamChunk(text="ok", done=True)

    agent.llm = SimpleNamespace(stream=stream)
    _ = [c async for c in agent.process_message_stream(message="Who sponsors it?", session_id="s1", page_context=PAGE)]
    return seen["enable_web_search"]


async def test_streamed_reply_with_a_fetched_record_does_not_start_web_search_on_low_confidence():
    assert await _enable_web_search_seen("## Bill Info (OpenStates)\nHouse vote 80-30") is False


async def test_streamed_reply_without_a_record_still_starts_web_search_on_low_confidence():
    assert await _enable_web_search_seen("") is True
