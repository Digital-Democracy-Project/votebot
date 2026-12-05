"""VOTEBOT-85: the "Status & votes" answer on the HR 185 bill page (US, 119th Congress) was outdated.

Ramon's test of the chat on that page, read from the prod agent's logs (votebot ops-handoff 743ba5a):
  * the button message names the page by TITLE ("What is the latest status and vote history for Epstein Files
    Transparency Act?", chat-widget widget.js: `title || id`), with no identifier in it; the pre-fetch then used a
    Pinecone title search that found another bill ("HR4405") instead of the page's "HR 185";
  * the capitalised words of the title ("Epstein Files Transparency") were looked up as a legislator ("Legislator not
    found in bill votes"), and so were "Yeah" and "Which" on other pages;
  * that failed lookup put "the bill may not have had a recorded vote yet" in front of the live bill info;
  * follow-ups with no status or vote word in them ran retrieval only, with no fresh api-v3 read.
The page, the title and the 4405 look-alike below are the real ones from those logs; the votes are made up.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from votebot.api.schemas.chat import PageContext
from votebot.config import Settings
from votebot.core.agent import VoteBotAgent

TITLE = "Epstein Files Transparency Act"
BUTTON_MESSAGE = f"What is the latest status and vote history for {TITLE}?"
PAGE = PageContext(type="bill", id="HR 185", title=TITLE, jurisdiction="US", session="119")


def _agent(*, title_search_hit: str | None = "HR 4405"):
    agent = VoteBotAgent.__new__(VoteBotAgent)
    agent.settings = Settings(pinecone_index_name="ddp-knowledge-base", _env_file=None)
    hits = []
    if title_search_hit:  # the look-alike the title search returns, well above the 0.7 cut-off
        hits = [SimpleNamespace(score=0.91, metadata={"gov_id": title_search_hit, "jurisdiction": "US"})]
    result = SimpleNamespace(found=True, bill_identifier="HR 185", votes=[object()])
    agent.bill_votes = SimpleNamespace(
        get_bill_info=AsyncMock(return_value=result),
        get_bill_info_by_url=AsyncMock(return_value=None),
        format_bill_info_document=lambda r, page_url=None: "LIVE-BILL-INFO",
        find_legislator_in_votes=MagicMock(return_value=None),
    )
    agent.retrieval = SimpleNamespace(
        vector_store=SimpleNamespace(query=AsyncMock(return_value=hits)), _legislative_scope=lambda page: {}
    )
    agent._own_page_url = lambda page, r: None
    agent.webflow_lookup = SimpleNamespace(get_bill_details=AsyncMock())
    return agent


def _asked_bill(agent) -> str:
    return agent.bill_votes.get_bill_info.await_args.kwargs["bill_identifier"]


class TestOnABillPageThePageNamesTheBill:
    async def test_the_button_message_reads_hr_185_not_the_title_search_hit(self):
        agent = _agent()
        out = await agent._prefetch_bill_info(BUTTON_MESSAGE, PAGE, None)
        assert out  # live bill info came back
        assert _asked_bill(agent) == "HR 185"  # was "HR4405"
        agent.retrieval.vector_store.query.assert_not_called()  # no title search on the bill's own page

    async def test_any_message_on_the_page_is_about_the_pages_bill(self):
        agent = _agent()
        await agent._prefetch_bill_info("what happened to it?", PAGE, None)
        assert _asked_bill(agent) == "HR 185"
        agent.retrieval.vector_store.query.assert_not_called()

    async def test_words_that_look_like_an_identifier_are_not_searched_for(self):
        agent = _agent()
        await agent._prefetch_bill_info("What is this bill's 2025 status and its latest vote?", PAGE, None)
        assert _asked_bill(agent) == "HR 185"  # the regex used to read "s 2025" as bill "S2025"

    async def test_a_bill_named_in_the_message_is_answered_from_the_pages_bill(self):
        agent = _agent()
        await agent._prefetch_bill_info("And what about HB 7 on this?", PAGE, None)
        assert _asked_bill(agent) == "HR 185"
        await agent._prefetch_bill_info("What happened to the Take It Down Act bill?", PAGE, None)
        assert _asked_bill(agent) == "HR 185"
        agent.retrieval.vector_store.query.assert_not_called()

    async def test_an_identifier_in_an_earlier_user_turn_does_not_replace_the_page(self):
        agent = _agent()
        history = [{"role": "user", "content": "Tell me about HB 99"}, {"role": "assistant", "content": "ok"}]
        await agent._prefetch_bill_info("What is the latest status?", PAGE, history)
        assert _asked_bill(agent) == "HR 185"

    async def test_the_pages_jurisdiction_wins_over_one_named_in_the_message(self):
        agent = _agent()
        await agent._prefetch_bill_info("Does Florida have a similar bill? What is the status here?", PAGE, None)
        asked = agent.bill_votes.get_bill_info.await_args.kwargs
        assert (asked["jurisdiction"], asked["session"]) == ("US", "119")


    async def test_a_page_with_no_jurisdiction_falls_back_as_before(self):
        agent = _agent()
        page = PageContext(type="bill", id="HR 185", title=TITLE, session="119")
        await agent._prefetch_bill_info("What is the latest status?", page, None)
        asked = agent.bill_votes.get_bill_info.await_args.kwargs
        assert (asked["bill_identifier"], asked["jurisdiction"]) == ("HR 185", "US")  # the page's bill, the old default

    async def test_a_message_naming_a_jurisdiction_is_used_only_when_the_page_has_none(self):
        agent = _agent()
        page = PageContext(type="bill", id="HR 185", title=TITLE, session="119")
        await agent._prefetch_bill_info("What is the latest status in Florida?", page, None)
        assert agent.bill_votes.get_bill_info.await_args.kwargs["bill_identifier"] == "HR 185"


class TestOffABillPageTheMessageIsStillSearched:
    GENERAL = PageContext(type="general", jurisdiction="US", session="119")

    async def test_an_identifier_in_the_message_is_read(self):
        agent = _agent()
        await agent._prefetch_bill_info("What is the status of HB 7?", self.GENERAL, None)
        assert _asked_bill(agent) == "HB7"

    async def test_a_bill_named_by_its_title_goes_through_the_title_search(self):
        agent = _agent()
        await agent._prefetch_bill_info("What happened to the Take It Down Act bill?", self.GENERAL, None)
        agent.retrieval.vector_store.query.assert_awaited_once()
        assert _asked_bill(agent) == "HR4405"

    async def test_an_identifier_in_an_earlier_user_turn_is_still_used(self):
        agent = _agent(title_search_hit=None)
        history = [{"role": "user", "content": "Tell me about HB 99"}, {"role": "assistant", "content": "ok"}]
        await agent._prefetch_bill_info("What is the latest status?", self.GENERAL, history)
        assert _asked_bill(agent) == "HB99"


class TestTitlesAndOrdinaryWordsAreNotLegislators:
    async def test_the_button_message_looks_up_no_legislator(self):
        agent = _agent()
        await agent._prefetch_bill_info(BUTTON_MESSAGE, PAGE, None)
        agent.bill_votes.find_legislator_in_votes.assert_not_called()  # was "Epstein Files Transparency"

    async def test_the_page_title_in_an_earlier_user_turn_is_not_a_legislator_either(self):
        agent = _agent()
        history = [{"role": "user", "content": BUTTON_MESSAGE}, {"role": "assistant", "content": "It passed."}]
        await agent._prefetch_bill_info("But this page says it passed the Senate", PAGE, history)
        agent.bill_votes.find_legislator_in_votes.assert_not_called()

    async def test_the_pages_own_identifier_in_the_message_is_not_a_legislator(self):
        # "HJR" is not on the extractor's stop list (the way "HR" is), so unless the page's id is taken out of the text
        # first, "What about HJR 12?" reads "HJR" as a person. Review of PR #107.
        agent = _agent()
        page = PageContext(type="bill", id="HJR 12", jurisdiction="US", session="119")
        await agent._prefetch_bill_info("What about HJR 12?", page, None)
        assert _asked_bill(agent) == "HJR 12"
        agent.bill_votes.find_legislator_in_votes.assert_not_called()

    def test_without_page_bill_names_takes_out_the_title_and_the_identifier_case_insensitively(self):
        page = PageContext(type="bill", id="HJR 12", title=TITLE, jurisdiction="US", session="119")
        out = VoteBotAgent._without_page_bill_names(f"What about hjr 12, the {TITLE.upper()}, today?", page)
        # the whole identifier and the whole title are gone ("HJR" and "12", every word of the title), the rest stays
        assert " ".join(out.split()) == "What about , the , today?"
        # not a bill page: the text is returned as it was
        assert VoteBotAgent._without_page_bill_names("What about HJR 12?", PageContext(type="general")) == "What about HJR 12?"

    @pytest.mark.parametrize("text", ["Yeah", "Yeah, that sounds right.", "Which one?", "However it went.", "Okay."])
    def test_a_lone_capitalised_word_that_starts_a_sentence_is_not_a_name(self, text):
        assert VoteBotAgent.__new__(VoteBotAgent)._extract_legislator_name(text) is None

    @pytest.mark.parametrize(
        "text,expected",
        [
            ("How did Moody vote?", "Moody"),  # the "did X vote" pattern, unchanged
            ("Ashley Moody is a senator", "Ashley Moody"),  # two words stay a name even at the start
            ("What about Warren?", "Warren"),  # a single word inside a sentence stays a candidate
            ("Yeah. Ashley Moody", "Ashley Moody"),  # the later run still counts
        ],
    )
    def test_real_names_are_still_found(self, text, expected):
        assert VoteBotAgent.__new__(VoteBotAgent)._extract_legislator_name(text) == expected

    async def test_a_named_legislator_is_still_looked_up(self):
        agent = _agent()
        await agent._prefetch_bill_info("How did Ashley Moody vote on this bill?", PAGE, None)
        assert agent.bill_votes.find_legislator_in_votes.call_args.kwargs["legislator_name"] == "Moody" or (
            agent.bill_votes.find_legislator_in_votes.call_args.kwargs["legislator_name"] == "Ashley Moody"
        )


class TestAFailedLegislatorLookupDoesNotHideTheLiveVotes:
    async def test_the_answer_keeps_the_live_bill_info_and_says_the_lookup_proves_nothing(self):
        agent = _agent()
        out = await agent._prefetch_bill_info("How did Ashley Moody vote on this bill?", PAGE, None)
        assert "LIVE-BILL-INFO" in out
        assert "recorded vote yet" not in out and "NOT found" not in out  # the old wording
        assert "says nothing about whether the bill has votes" in out
        assert "authoritative" in out


class TestFollowUpsReadApiV3Again:
    @pytest.fixture
    def agent(self):
        a = VoteBotAgent.__new__(VoteBotAgent)
        a.settings = SimpleNamespace(bill_votes_tool_enabled=True, bill_votes_rag_confidence_threshold=0.4)
        return a

    def _fires(self, agent, message, history, page=PAGE):
        return agent._should_use_bill_votes_tool(1.0, message, page, history)

    def test_a_follow_up_with_no_status_or_vote_word_still_fires_after_a_status_question(self, agent):
        history = [{"role": "user", "content": BUTTON_MESSAGE}, {"role": "assistant", "content": "It is in committee."}]
        assert self._fires(agent, "And the House?", history) is True
        assert self._fires(agent, "Who sponsored it?", history) is True

    def test_without_an_earlier_status_or_vote_question_it_does_not(self, agent):
        history = [{"role": "user", "content": "Summarize this bill"}, {"role": "assistant", "content": "It does X."}]
        assert self._fires(agent, "And the House?", history) is False
        assert self._fires(agent, "And the House?", None) is False

    def test_only_a_user_turn_counts_not_a_bot_answer_that_mentions_votes(self, agent):
        history = [{"role": "user", "content": "Summarize this bill"}, {"role": "assistant", "content": "It was voted on and passed."}]
        assert self._fires(agent, "And the House?", history) is False

    def test_only_the_two_latest_user_turns_count(self, agent):
        old = [{"role": "user", "content": BUTTON_MESSAGE}, {"role": "assistant", "content": "ok"}]
        newer = [
            {"role": "user", "content": "Summarize this bill"}, {"role": "assistant", "content": "ok"},
            {"role": "user", "content": "Pros and cons?"}, {"role": "assistant", "content": "ok"},
        ]
        assert self._fires(agent, "And the House?", old + newer) is False

    def test_any_next_message_after_a_status_turn_fires_by_design(self, agent):
        # Intentional (VOTEBOT-85): the two-turn window is the bound, not the topic of the next message. A page chat is
        # about the page's bill, so one more api-v3 read is cheap and its context is about the same bill.
        history = [{"role": "user", "content": BUTTON_MESSAGE}, {"role": "assistant", "content": "ok"}]
        assert self._fires(agent, "Thanks, what are the pros and cons?", history) is True

    def test_a_page_that_is_not_a_bill_page_is_unchanged(self, agent):
        history = [{"role": "user", "content": BUTTON_MESSAGE}, {"role": "assistant", "content": "ok"}]
        general = PageContext(type="general")
        assert self._fires(agent, "And the House?", history, general) is False
