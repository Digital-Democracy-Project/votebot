"""VOTEBOT-100 (plan step L1, reworked 12-21): the model sees EVERY candidate with a state and a current/former flag,
plus one sentence on what the voter wrote. No code filters or chooses people.

Fixtures have the shape api-v3's /people sends (jurisdiction id, current_role). Names are the public office-holder
examples of the plan's case set; no record id is real.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from votebot.api.schemas.chat import PageContext
from votebot.core import agent as agent_module
from votebot.core.agent import VoteBotAgent
from votebot.services.legislators import (
    NO_MATCH,
    UNAVAILABLE,
    Legislator,
    LegislatorLookupService,
    PeopleMatch,
    format_legislators,
)
from tests.unit.test_legislators_live import REAL_CLIENT, _raw, _service

GENERAL = PageContext(type="general")


def person(name, code, *, current=True, n=0) -> Legislator:
    return Legislator(
        person_id=f"ocd-person/{code.lower()}-{n}-{name.replace(' ', '')}", name=name, party="Democratic",
        title="Senator" if current else "", chamber="Senate" if current else "", district=str(10 + n) if current else "",
        jurisdiction=f"place {code}", current=current, jurisdiction_code=code,
    )


def agent_with(*answers) -> VoteBotAgent:
    """An agent whose people lookup answers the calls in order (the fake records every call)."""
    a = VoteBotAgent.__new__(VoteBotAgent)
    a.settings = SimpleNamespace(bill_filter_key="ocd_bill_id")
    a.legislators = SimpleNamespace(find_by_id=AsyncMock(), find_by_name=AsyncMock(side_effect=list(answers)))
    return a


def calls(a):
    return [tuple(c.args) for c in a.legislators.find_by_name.await_args_list]


def listed(text) -> list[str]:
    return [ln for ln in text.splitlines() if ln.startswith("- ")]


MARKS = PeopleMatch([person("Mark Johnson", c, n=i) for i, c in enumerate(["AR", "MN", "MT", "OH"])], 4)
SMITHS_CUT_SHORT = PeopleMatch([person("Pat Smith", c, n=i) for i, c in enumerate(["AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "KS"])], 57)


class TestEveryCandidateShown:
    async def test_a_complete_list_shows_everyone_with_state_and_flag_and_no_second_call(self):
        a = agent_with(MARKS)
        text = await a._legislator_context_from_api_v3("Who is Mark Johnson in Ohio?", GENERAL)
        assert calls(a) == [("Mark Johnson", None)]
        assert len(listed(text)) == 4  # nobody is dropped, the Ohio one and the three others
        for code in ("AR", "MN", "MT", "OH"):
            assert f"[{code}, current member]" in text

    async def test_a_person_of_another_state_is_still_shown(self):
        two = PeopleMatch([person("Adam Smith", "WA"), person("Adam Smith", "KS", n=1)], 2)
        text = await agent_with(two)._legislator_context_from_api_v3("Who is Adam Smith in Texas?", GENERAL)
        assert "[WA, current member]" in text and "[KS, current member]" in text
        assert "No current member" not in text  # no canned verdict: the model judges

    async def test_former_members_are_shown_flagged_after_the_current_ones(self):
        match = PeopleMatch([person("Old Smith", "KS", current=False), person("Pat Smith", "WA", n=1)], 2)
        text = await agent_with(match)._legislator_context_from_api_v3("Who is Senator Smith in Kansas?", GENERAL)
        rows = listed(text)
        assert "Pat Smith" in rows[0] and "[WA, current member]" in rows[0]
        assert "Old Smith" in rows[1] and "[KS, former member]" in rows[1]

    async def test_the_one_sentence_says_what_the_voter_wrote_with_the_state(self):
        text = await agent_with(MARKS)._legislator_context_from_api_v3("Who is Mark Johnson in Ohio?", GENERAL)
        assert 'The voter wrote the name "Mark Johnson" and the state OH.' in text
        assert "if more than one fits, ask the voter which one" in text

    async def test_the_one_sentence_without_a_typed_state_names_only_the_name(self):
        text = await agent_with(MARKS)._legislator_context_from_api_v3("Who is Mark Johnson?", GENERAL)
        assert 'The voter wrote the name "Mark Johnson". ' in text and "and the state" not in text
        assert len(listed(text)) == 4

    async def test_a_single_person_is_still_a_profile(self):
        foxx = PeopleMatch([person("Virginia Foxx", "NC")], 1)
        a = agent_with(foxx)
        text = await a._legislator_context_from_api_v3("Tell me about Representative Virginia Foxx", GENERAL)
        assert calls(a) == [("Foxx", None)] and "Legislator Profile" in text and "Virginia Foxx" in text


class TestSecondLookupForACutShortList:
    async def test_one_more_call_with_the_state_and_its_people_are_added_in_front(self):
        kansas = PeopleMatch([person("Pat Smith", "KS", n=1), person("Lee Smith", "KS", n=2)], 2)
        a = agent_with(SMITHS_CUT_SHORT, kansas)
        text = await a._legislator_context_from_api_v3("Who is Senator Smith in Kansas?", GENERAL)
        assert calls(a) == [("Smith", None), ("Smith", "KS")]
        rows = listed(text)
        assert "[KS, current member]" in rows[0] and "[KS, current member]" in rows[1]
        assert len(rows) == 12 and "[AL, current member]" in text  # the others stay in view
        assert "More people match than are listed" in text  # 57 match in all: the warning is kept

    async def test_a_person_in_both_answers_is_listed_once(self):
        both = PeopleMatch([SMITHS_CUT_SHORT.people[-1]], 1)  # the first answer's Kansas person
        text = await agent_with(SMITHS_CUT_SHORT, both)._legislator_context_from_api_v3("Who is Senator Smith in Kansas?", GENERAL)
        assert len(listed(text)) == 10

    @pytest.mark.parametrize("second", [
        None,  # the call failed
        PeopleMatch([person("Pat Smith", "KS", n=1)], 40),  # cut short itself
        PeopleMatch([], 0),  # nobody
    ])
    async def test_a_failed_or_cut_short_second_call_keeps_the_first_answer(self, second):
        a = agent_with(SMITHS_CUT_SHORT, second)
        text = await a._legislator_context_from_api_v3("Who is Senator Smith in Kansas?", GENERAL)
        assert "More people match than are listed" in text and len(listed(text)) == 10 and len(calls(a)) == 2

    async def test_a_second_call_past_the_shared_deadline_keeps_the_first_answer(self, monkeypatch):
        async def slow(name, state=None):
            if state is None:
                return SMITHS_CUT_SHORT
            await asyncio.sleep(5)
            return PeopleMatch([person("Pat Smith", "KS", n=1)], 1)

        a = agent_with()
        a.legislators.find_by_name = AsyncMock(side_effect=slow)
        monkeypatch.setattr(agent_module, "_enrichment_budget_left", lambda: 1.05)
        text = await a._legislator_context_from_api_v3("Who is Senator Smith in Kansas?", GENERAL)
        assert text == format_legislators(SMITHS_CUT_SHORT, asked="Smith", typed_state="KS")

    async def test_no_state_typed_means_no_second_call(self):
        a = agent_with(SMITHS_CUT_SHORT)
        await a._legislator_context_from_api_v3("Who is Senator Smith?", GENERAL)
        assert len(calls(a)) == 1

    async def test_a_state_that_is_in_no_table_makes_no_second_call(self):
        a = agent_with(SMITHS_CUT_SHORT)
        await a._legislator_context_from_api_v3("Who is Senator Smith in Atlantis?", GENERAL)
        assert len(calls(a)) == 1


class TestTruncationStaysSaid:
    async def test_the_merged_list_keeps_the_first_answers_total(self):
        kansas = PeopleMatch([person("Pat Smith", "KS", n=1)], 1)
        a = agent_with(SMITHS_CUT_SHORT, kansas)
        merged = await a._complete_candidates("Smith", "KS", SMITHS_CUT_SHORT)
        assert merged.total == 57 and not merged.complete


class TestUnchanged:
    async def test_a_legislator_page_with_a_person_id_is_unchanged(self):
        a = agent_with()
        a.legislators.find_by_id = AsyncMock(return_value=PeopleMatch([person("Mark Johnson", "OH")], 1))
        text = await a._legislator_context_from_api_v3(
            "How does he vote in Ohio?", PageContext(type="legislator", id="ocd-person/abc", title="Mark Johnson"))
        a.legislators.find_by_id.assert_awaited_once_with("ocd-person/abc")
        a.legislators.find_by_name.assert_not_called()
        assert text == format_legislators(PeopleMatch([person("Mark Johnson", "OH")], 1))

    async def test_a_legislator_page_without_an_id_does_not_read_the_message_state(self):
        a = agent_with(PeopleMatch([person("Mark Johnson", "OH"), person("Mark Johnson", "MN", n=1)], 2))
        text = await a._legislator_context_from_api_v3(
            "Contact him in Texas", PageContext(type="legislator", id="1", title="Mark Johnson", jurisdiction="OH"))
        assert calls(a) == [("Mark Johnson", "OH")] and "and the state" not in text

    async def test_failure_and_no_match_keep_todays_texts(self):
        assert await agent_with(None)._legislator_context_from_api_v3("Who is Senator Nobody in Ohio?", GENERAL) == UNAVAILABLE
        assert await agent_with(PeopleMatch())._legislator_context_from_api_v3("Who is Senator Nobody in Ohio?", GENERAL) == NO_MATCH.format(asked="Nobody")


class TestJurisdictionCodeFromTheRecord:
    @pytest.mark.parametrize("jid, code", [
        ("ocd-jurisdiction/country:us/state:oh/government", "OH"),
        ("ocd-jurisdiction/country:us/district:dc/government", "DC"),
        ("ocd-jurisdiction/country:us/government", "US"),
        ("", ""),
    ])
    async def test_the_code_is_read_from_the_jurisdiction_id(self, monkeypatch, jid, code):
        raw = _raw(jurisdiction={"id": jid, "name": "x", "classification": "state"})
        match = await _service(monkeypatch, lambda r: httpx.Response(200, json={"results": [raw]})).find_by_name("Ashley Moody")
        assert match.people[0].jurisdiction_code == code

    def test_complete_means_nobody_is_missing(self):
        assert PeopleMatch([person("A", "OH")], 1).complete and not PeopleMatch([person("A", "OH")], 12).complete
