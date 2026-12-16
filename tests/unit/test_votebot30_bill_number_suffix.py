"""VOTEBOT-30: a bill number with a trailing letter ("HB 5601E", Florida special sessions; "SJR 2F") is read whole.

Found on the local dev VoteBot (2026-10-07), FL 2026E HB 5601E over the websocket: the streaming pre-fetch captured
`\\d+` only, so "Who voted in HB 5601E?" looked up "HB5601" ("Bill not found in OpenStates", no live votes). The same
digits-only pattern sat in `_extract_bill_from_text` (agent.py) and `RetrievalService._extract_bill_from_query`
(retrieval.py), where a trailing letter made the identifier unreadable altogether (the pattern's `\\b` cannot follow
"5601" in "5601E"). All of them now take the number from one shared pattern, BILL_NUMBER_PATTERN.
"""

from __future__ import annotations

import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from votebot.api.schemas.chat import PageContext
from votebot.config import Settings
from votebot.core.agent import VoteBotAgent
from votebot.core.retrieval import BILL_NUMBER_PATTERN, RetrievalService

# A page that is not a bill page, as the chat widget sends it from a list: only the jurisdiction and session.
FL_LIST_PAGE = PageContext(type="general", jurisdiction="FL", session="2026E")


def _agent() -> VoteBotAgent:
    agent = VoteBotAgent.__new__(VoteBotAgent)
    agent.settings = Settings(pinecone_index_name="ddp-knowledge-base", _env_file=None)
    result = SimpleNamespace(found=True, bill_identifier="HB 5601E", votes=[object()])
    agent.bill_votes = SimpleNamespace(
        get_bill_info=AsyncMock(return_value=result),
        get_bill_info_by_url=AsyncMock(return_value=None),
        format_bill_info_document=lambda r, page_url=None: "LIVE-BILL-INFO",
        find_legislator_in_votes=MagicMock(return_value=None),
    )
    agent.retrieval = SimpleNamespace(
        vector_store=SimpleNamespace(query=AsyncMock(return_value=[])), _legislative_scope=lambda page: {}
    )
    agent._own_page_url = lambda page, r: None
    agent.webflow_lookup = SimpleNamespace(get_bill_details=AsyncMock())
    return agent


def _asked_bill(agent) -> str:
    return agent.bill_votes.get_bill_info.await_args.kwargs["bill_identifier"]


# What the message says -> the identifier the live lookup must get, exactly as written (letter kept, upper case).
READ_WHOLE = [
    ("Who voted in HB 5601E?", "HB5601E"),
    ("What is the status of HB 5601E?", "HB5601E"),
    ("who voted on hb5601e", "HB5601E"),
    ("Did SJR 2F pass?", "SJR2F"),
    ("How did hb 12 go?", "HB12"),
    ("Who voted in HB 7089?", "HB7089"),  # no trailing letter: unchanged
    ("Is HB 12th a typo?", "HB12"),  # a letter that starts a word is not a suffix
]


class TestThePrefetchReadsTheWholeNumber:
    @pytest.mark.parametrize("message,expected", READ_WHOLE)
    async def test_the_identifier_the_lookup_gets(self, message, expected):
        agent = _agent()
        await agent._prefetch_bill_info(message, FL_LIST_PAGE, None)
        assert _asked_bill(agent) == expected

    async def test_the_jurisdiction_and_session_of_the_page_still_go_with_it(self):
        agent = _agent()
        await agent._prefetch_bill_info("Who voted in HB 5601E?", FL_LIST_PAGE, None)
        kwargs = agent.bill_votes.get_bill_info.await_args.kwargs
        assert (kwargs["bill_identifier"], kwargs["jurisdiction"]) == ("HB5601E", "FL")

    async def test_on_the_bills_own_page_the_page_is_read_first_then_the_typed_bill(self):
        agent = _agent()
        page = PageContext(type="bill", id="HB 5601E", jurisdiction="FL", session="2026E")
        await agent._prefetch_bill_info("And what about HB 7 on this?", page, None)
        asked = [c.kwargs["bill_identifier"] for c in agent.bill_votes.get_bill_info.await_args_list]
        assert asked == ["HB 5601E", "HB7"]  # VOTEBOT-85: the page's id first; VOTEBOT-114: the typed bill too


class TestTheOtherPlacesReadItToo:
    @pytest.mark.parametrize("text,expected", READ_WHOLE)
    def test_extract_bill_from_text(self, text, expected):
        agent = VoteBotAgent.__new__(VoteBotAgent)
        identifier, _ = agent._extract_bill_from_text(text)
        # "HB 12th" is no identifier here (this pattern ends on a word boundary, as before); every other row reads whole
        assert identifier == (None if text == "Is HB 12th a typo?" else expected)

    def test_extract_bill_from_text_full_names_and_dotted_prefixes(self):
        agent = VoteBotAgent.__new__(VoteBotAgent)
        assert agent._extract_bill_from_text("What about House Bill 5601E?")[0] == "HB5601E"
        assert agent._extract_bill_from_text("What about H.B. 5601E?")[0] == "HB5601E"

    @pytest.mark.parametrize("query,expected_id,expected_number", [
        ("Who voted in HB 5601E?", "HB5601E", "5601E"),
        ("SJR 2F results", "SJR2F", "2F"),
        ("hb 363", "HB363", "363"),
    ])
    def test_retrieval_extracts_the_whole_bill_number(self, query, expected_id, expected_number):
        info = RetrievalService.__new__(RetrievalService)._extract_bill_from_query(query)
        assert (info.bill_id, info.bill_number) == (expected_id, expected_number)

    def test_the_slug_pattern_of_a_lettered_bill_finds_its_slug(self):
        info = RetrievalService.__new__(RetrievalService)._extract_bill_from_query("HB 5601E")
        assert re.search(info.slug_pattern, "fl-2026e-hb-5601e", re.IGNORECASE)  # the pattern allows a hyphen
        assert re.search(info.slug_pattern, "fl-2026e-hb5601e", re.IGNORECASE)


class TestWordsAreNotIdentifiers:
    @pytest.mark.parametrize("text", ["It has 12 items", "tell us 5 things", "the bonus 3 plan", "Who voted in 2026E?"])
    def test_no_identifier_in_ordinary_words(self, text):
        agent = VoteBotAgent.__new__(VoteBotAgent)
        assert agent._extract_bill_from_text(text)[0] is None
        assert RetrievalService.__new__(RetrievalService)._extract_bill_from_query(text) is None


class TestTheSharedPattern:
    @pytest.mark.parametrize("text,whole", [
        ("5601E", "5601E"), ("5601E?", "5601E"), ("2F", "2F"), ("12", "12"), ("12th", "12"), ("12 E", "12"),
        ("12e3", "12"),
        # known trade: one letter right after the digits is a suffix, so a bare plural "100s" reads as "100S" (rare)
        ("100s", "100s"),
    ])
    def test_a_letter_counts_only_when_it_ends_the_number(self, text, whole):
        assert re.match(BILL_NUMBER_PATTERN, text).group(0) == whole
