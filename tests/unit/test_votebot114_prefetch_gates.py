"""VOTEBOT-114 (R3): the bill pre-fetch has no word gate; a typed second bill is read too; no vote is picked for the model."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from tests.unit.test_agent_nonstreaming_enrichment import _agent as _rest_agent
from votebot.api.schemas.chat import PageContext
from votebot.config import Settings
from votebot.core.agent import VoteBotAgent
from votebot.services.bill_votes import BillVote, BillVotesService, VoteRecord

PAGE = PageContext(type="bill", id="HB 1", jurisdiction="FL", session="2026")


def _agent(find=None):
    agent = VoteBotAgent.__new__(VoteBotAgent)
    agent.settings = Settings(pinecone_index_name="ddp-knowledge-base", bill_votes_tool_enabled=True, _env_file=None)

    async def get_bill_info(**kw):
        return SimpleNamespace(found=True, bill_identifier=kw["bill_identifier"], votes=[object()], marker=kw["bill_identifier"])

    agent.bill_votes = SimpleNamespace(
        get_bill_info=AsyncMock(side_effect=get_bill_info),
        get_bill_info_by_url=AsyncMock(return_value=None),
        format_bill_info_document=lambda r, page_url=None: f"RECORD-OF-{r.marker}",
        find_legislator_in_votes=MagicMock(return_value=find),
    )
    agent.retrieval = SimpleNamespace(
        vector_store=SimpleNamespace(query=AsyncMock(return_value=[])), _legislative_scope=lambda page: {}
    )
    agent._own_page_url = lambda page, r: None
    agent.webflow_lookup = SimpleNamespace(get_bill_details=AsyncMock())
    return agent


def _asked(agent):
    return [(c.kwargs["bill_identifier"], c.kwargs["jurisdiction"], c.kwargs["session"]) for c in agent.bill_votes.get_bill_info.await_args_list]


class TestAcceptance2TheTypedSecondBill:
    async def test_hb_2_typed_on_hb_1s_page_fetches_both_the_pages_first(self):
        agent = _agent()
        out = await agent._prefetch_bill_info("How is HB 2 different?", PAGE, None)
        assert _asked(agent) == [("HB 1", "FL", "2026"), ("HB2", "FL", "2026")]
        assert out.index("RECORD-OF-HB 1") < out.index("RECORD-OF-HB2")

    async def test_each_record_says_whose_it_is(self):
        out = await _agent()._prefetch_bill_info("How is HB 2 different?", PAGE, None)
        page_at, typed_at = out.index("The bill on the visitor's page"), out.index("A bill the visitor typed")
        assert page_at < out.index("RECORD-OF-HB 1") < typed_at < out.index("RECORD-OF-HB2")

    async def test_the_pages_own_number_typed_again_is_one_fetch_and_no_label(self):
        agent = _agent()
        out = await agent._prefetch_bill_info("tell me about hb1", PAGE, None)
        assert len(_asked(agent)) == 1 and "visitor's page" not in out

    async def test_a_page_with_no_typed_bill_is_one_fetch_and_no_label(self):
        agent = _agent()
        out = await agent._prefetch_bill_info("who sponsored this?", PAGE, None)
        assert _asked(agent) == [("HB 1", "FL", "2026")] and "visitor's page" not in out

    async def test_a_typed_bill_in_another_state_does_not_borrow_the_pages_session(self):
        agent = _agent()
        page = PageContext(type="bill", id="HB 1", jurisdiction="FL", session="2025")  # not the clock year
        await agent._prefetch_bill_info("and what about Nevada AB 12?", page, None)
        (page_call, typed_call) = _asked(agent)
        assert page_call == ("HB 1", "FL", "2025")
        assert typed_call[:2] == ("AB12", "NV") and typed_call[2] != "2025"

    async def test_a_typed_bill_that_is_not_found_leaves_the_pages_record_alone(self):
        agent = _agent()
        real = agent.bill_votes.get_bill_info.side_effect

        async def only_the_page(**kw):
            return await real(**kw) if kw["bill_identifier"] == "HB 1" else None

        agent.bill_votes.get_bill_info.side_effect = only_the_page
        out = await agent._prefetch_bill_info("How is HB 2 different?", PAGE, None)
        assert "RECORD-OF-HB 1" in out and "visitor's page" not in out


class TestTitleAndHistoryPathsAreUnchanged:
    GENERAL = PageContext(type="general", jurisdiction="US", session="119")

    async def test_the_title_search_still_resolves_a_named_bill(self):
        agent = _agent()
        agent.retrieval.vector_store.query = AsyncMock(
            return_value=[SimpleNamespace(score=0.91, metadata={"gov_id": "HR 4405", "jurisdiction": "US"})]
        )
        await agent._prefetch_bill_info("What happened to the Take It Down Act bill?", self.GENERAL, None)
        agent.retrieval.vector_store.query.assert_awaited_once()
        assert _asked(agent)[0][0] == "HR4405"

    async def test_a_bill_in_an_earlier_user_turn_is_still_used(self):
        agent = _agent()
        history = [{"role": "user", "content": "Tell me about HB 99"}, {"role": "assistant", "content": "ok"}]
        await agent._prefetch_bill_info("What is the latest status?", self.GENERAL, history)
        assert _asked(agent)[0][0] == "HB99"


class TestTheNonStreamingToolPathFollowsTheSameFunction:
    @pytest.mark.parametrize(
        "page,message,expected",
        [
            (PageContext(type="bill", id="HR 1"), "who sponsored this?", True),
            (PageContext(type="general"), "tell me about HB 5", True),
            (PageContext(type="general"), "how did the senate vote on it?", False),
        ],
    )
    async def test_the_rest_path_enables_the_tool_exactly_when_the_trigger_says(self, page, message, expected):
        agent, _ = _rest_agent()
        del agent._should_use_bill_votes_tool  # the real method, not the helper's stub
        agent.settings = Settings(pinecone_index_name="ddp-knowledge-base", bill_votes_tool_enabled=True, _env_file=None)
        seen = {}

        async def complete(**kw):
            seen.update(kw)
            from votebot.services.llm import LLMResponse

            return LLMResponse(content="ok", tokens_used=1, model="fake", web_citations=[])

        agent.llm = SimpleNamespace(complete=complete)
        agent.bill_votes = SimpleNamespace()
        calls = []
        real = agent._should_use_bill_votes_tool
        agent._should_use_bill_votes_tool = lambda *a, **k: calls.append(a) or real(*a, **k)  # a spy on the one function
        await agent.process_message(message=message, session_id="s", page_context=page)
        assert len(calls) == 1 and calls[0][0] == message  # the REST path asked the shared function, once
        assert seen["enable_bill_votes"] is expected
        assert agent._should_use_bill_votes_tool(message, page, None) is expected


def _event(motion, date, who, option):
    return BillVote("v", motion, "passed", date, "house", 1, 0, 0, [VoteRecord("p", who, option)])


class TestNoVoteIsPickedForTheModel:
    EVENTS = [
        _event("Motion to table", "2026-02-01", "Ashley Moody", "no"),
        _event("Passage of the bill", "2026-03-01", "Ashley Moody", "yes"),
        _event("Cloture", "2026-01-01", "Ashley Moody", "no"),
    ]

    def test_every_vote_comes_back_in_the_records_order(self):
        found = BillVotesService.find_legislator_in_votes(SimpleNamespace(), "Ashley Moody", self.EVENTS, "HB 1")
        assert [v["motion"] for v in found] == ["Motion to table", "Passage of the bill", "Cloture"]
        assert not any("note" in v or "total_votes_on_bill" in v for v in found)

    def test_a_member_with_no_vote_is_none(self):
        assert BillVotesService.find_legislator_in_votes(SimpleNamespace(), "Nobody Here", self.EVENTS, "HB 1") is None

    async def test_the_prompt_lists_all_of_them_with_no_definitive_label(self):
        found = BillVotesService.find_legislator_in_votes(SimpleNamespace(), "Ashley Moody", self.EVENTS, "HB 1")
        agent = _agent(find=found)
        out = await agent._prefetch_bill_info("How did Ashley Moody vote?", PAGE, None)
        assert "definitive" not in out.lower() and "authoritative vote record" not in out
        assert out.count("Motion to table") == 1 and "Passage of the bill" in out and "Cloture" in out
