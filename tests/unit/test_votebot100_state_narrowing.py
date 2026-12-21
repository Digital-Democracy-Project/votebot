"""VOTEBOT-100 (plan step L1): a state the voter typed narrows a LIST of people; it never replaces the lookup.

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


class TestNarrowing:
    async def test_L1_1_a_complete_list_is_narrowed_to_the_named_state_with_no_second_call(self):
        a = agent_with(MARKS)
        text = await a._legislator_context_from_api_v3("Who is Mark Johnson in Ohio?", GENERAL)
        assert calls(a) == [("Mark Johnson", None)]  # the first call is today's: no state
        assert "Legislator Profile" in text and "place OH" in text and "place AR" not in text and "Several" not in text

    async def test_L1_2_no_state_typed_is_exactly_today(self):
        a = agent_with(MARKS)
        text = await a._legislator_context_from_api_v3("Who is Mark Johnson?", GENERAL)
        assert calls(a) == [("Mark Johnson", None)]
        assert text == format_legislators(MARKS, asked="Mark Johnson")  # byte for byte
        assert len(listed(text)) == 4

    async def test_L1_3_a_cut_short_answer_gets_exactly_one_more_call_with_the_state(self):
        kansas = PeopleMatch([person("Pat Smith", "KS", n=1), person("Lee Smith", "KS", n=2)], 2)
        a = agent_with(SMITHS_CUT_SHORT, kansas)
        text = await a._legislator_context_from_api_v3("Who is Senator Smith in Kansas?", GENERAL)
        assert calls(a) == [("Smith", None), ("Smith", "KS")]
        assert len(listed(text)) == 2 and "place KS" in text and "place AL" not in text and "More people match" not in text

    async def test_L1_3b_one_person_of_the_state_in_a_cut_short_answer_is_not_chosen_from_it(self):
        kansas = PeopleMatch([person("Pat Smith", "KS", n=1), person("Lee Smith", "KS", n=2), person("Ann Smith", "KS", n=3)], 3)
        a = agent_with(SMITHS_CUT_SHORT, kansas)
        text = await a._legislator_context_from_api_v3("Who is Senator Smith in Kansas?", GENERAL)
        assert len(calls(a)) == 2 and len(listed(text)) == 3 and "Legislator Profile" not in text

    @pytest.mark.parametrize("second", [
        None,  # the call failed
        PeopleMatch([person("Pat Smith", "KS", n=1)], 40),  # cut short itself
    ])
    async def test_L1_3c_a_failed_or_cut_short_second_call_chooses_nobody(self, second):
        a = agent_with(SMITHS_CUT_SHORT, second)
        text = await a._legislator_context_from_api_v3("Who is Senator Smith in Kansas?", GENERAL)
        assert text == format_legislators(SMITHS_CUT_SHORT, asked="Smith") and "More people match than are listed" in text
        assert "Legislator Profile" not in text and len(calls(a)) == 2

    async def test_L1_3c_a_second_call_past_the_shared_deadline_chooses_nobody(self, monkeypatch):
        async def slow(name, state=None):
            if state is None:
                return SMITHS_CUT_SHORT
            await asyncio.sleep(5)
            return PeopleMatch([person("Pat Smith", "KS", n=1)], 1)

        a = agent_with()
        a.legislators.find_by_name = AsyncMock(side_effect=slow)
        monkeypatch.setattr(agent_module, "_enrichment_budget_left", lambda: 1.05)  # the hard stop; the second call's own stop is one second sooner
        text = await a._legislator_context_from_api_v3("Who is Senator Smith in Kansas?", GENERAL)
        assert text == format_legislators(SMITHS_CUT_SHORT, asked="Smith")

    async def test_L1_3d_one_current_plus_former_is_the_current_one_with_no_second_call(self):
        match = PeopleMatch([person("Pat Smith", "WA", n=1), person("Old Smith", "KS", current=False), person("Older Smith", "KS", current=False, n=2)], 3)
        a = agent_with(match)
        text = await a._legislator_context_from_api_v3("Who is Senator Smith in Kansas?", GENERAL)
        assert len(calls(a)) == 1 and "Pat Smith" in text and "Old" not in text  # today's rule: the current one

    async def test_L1_3d_former_people_never_stand_for_the_named_state(self):
        match = PeopleMatch([person("Pat Smith", "WA", n=1), person("Lee Smith", "OR", n=2), person("Old Smith", "KS", current=False)], 3)
        text = await agent_with(match)._legislator_context_from_api_v3("Who is Senator Smith in Kansas?", GENERAL)
        assert "Old Smith" not in text and "No current member of KS" in text and len(listed(text)) == 2

    async def test_L1_4_a_state_like_name_does_not_replace_the_lookup(self):
        foxx = PeopleMatch([person("Virginia Foxx", "NC")], 1)
        a = agent_with(foxx)
        text = await a._legislator_context_from_api_v3("Tell me about Representative Virginia Foxx", GENERAL)
        assert calls(a) == [("Foxx", None)]  # the name reader drops "Virginia"; no filtered call
        assert "Virginia Foxx" in text and "place NC" in text and "No current member" not in text

    async def test_L1_5_a_state_nobody_lives_in_narrows_nothing_and_is_said(self):
        two = PeopleMatch([person("Adam Smith", "WA"), person("Adam Smith", "KS", n=1)], 2)
        a = agent_with(two)
        text = await a._legislator_context_from_api_v3("Who is Adam Smith in Texas?", GENERAL)
        assert len(calls(a)) == 1
        assert text.startswith("## No current member of TX matched") and "place WA" in text and "place KS" in text

    async def test_a_second_answer_with_nobody_in_the_state_says_so_and_keeps_the_first_list(self):
        a = agent_with(SMITHS_CUT_SHORT, PeopleMatch([], 0))
        text = await a._legislator_context_from_api_v3("Who is Senator Smith in Utah?", GENERAL)
        assert "No current member of UT matched" in text and "More people match than are listed" in text

    async def test_L1_6_a_legislator_page_with_a_person_id_is_unchanged(self):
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
        assert calls(a) == [("Mark Johnson", "OH")] and "No current member" not in text

    async def test_L1_7_a_state_that_is_in_no_table_is_not_used(self):
        a = agent_with(MARKS)
        text = await a._legislator_context_from_api_v3("Who is Mark Johnson in Atlantis?", GENERAL)
        assert len(calls(a)) == 1 and len(listed(text)) == 4 and "No current member" not in text

    async def test_L1_8_failure_and_no_match_keep_todays_texts(self):
        assert await agent_with(None)._legislator_context_from_api_v3("Who is Senator Nobody in Ohio?", GENERAL) == UNAVAILABLE
        assert await agent_with(PeopleMatch())._legislator_context_from_api_v3("Who is Senator Nobody in Ohio?", GENERAL) == NO_MATCH.format(asked="Nobody")

    async def test_a_bare_word_after_who_is_is_taken_when_the_state_leaves_exactly_one(self):
        a = agent_with(PeopleMatch([person("Pat Smith", "WA"), person("Lee Smith", "KS", n=1)], 2))
        text = await a._legislator_context_from_api_v3("Who is Smith in Kansas?", GENERAL)
        assert "Lee Smith" in text and "Pat Smith" not in text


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
