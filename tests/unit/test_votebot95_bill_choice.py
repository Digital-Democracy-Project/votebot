"""VOTEBOT-95 (plan step C): the matched bill's own session, and asking the voter when two sessions fit.

Pure rules first (`utils/bill_choice.py`), then the agent (retrieval -> pre-fetch -> question) with fakes, then the
websocket flow (question, reply, list, repeat, stop). No network, no model: every client is a fake that records its calls.
Acceptance ids are the plan's (step C, 1 to 29)."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from structlog.testing import capture_logs

from votebot.api.schemas.chat import PageContext
from votebot.config import Settings
from votebot.core.agent import VoteBotAgent
from votebot.core.retrieval import RetrievalResult
from votebot.services.bill_tool import BillTool
from votebot.services.bill_votes import BillInfoResult
from votebot.services.llm import StreamChunk
from votebot.utils import bill_choice
from votebot.utils.bill_choice import (
    BillCandidate,
    VoterChoice,
    build_question,
    clock_year_session,
    decide_session,
    list_turn,
    read_reply,
)

VA26 = BillCandidate("ocd-bill/va26", "HJ 14", "VA", "2026", "Constitutional amendment; tax exemption")
VA27 = BillCandidate("ocd-bill/va27", "HJ 14", "VA", "2027", "Constitutional amendment; tax exemption")
NV84 = BillCandidate("ocd-bill/nv84", "AB 12", "NV", "84", "A title")
SC = BillCandidate("ocd-bill/sc", "H 3003", "SC", "2027-2028", "A title")
SESSIONS = {
    "2026": {"identifier": "2026", "name": "2026 Regular Session", "start_date": "2026-01-14", "end_date": "2026-03-14"},
    "2027": {"identifier": "2027", "name": "2027 Regular Session", "start_date": "2027-01-13", "end_date": "2027-03-13"},
}


def decide(candidates, **kw):
    args = dict(page_session=None, jurisdiction="VA", bill_identifier="HJ14", candidates=candidates, choice=None) | kw
    return decide_session(**args)


# ---- the one rule (acceptance 1, 2, 4, 5, 11) ----------------------------------------------------------------------


class TestDecideSession:
    def test_one_match_uses_its_own_session_exactly(self):
        d = decide([NV84], jurisdiction="NV", bill_identifier="AB12")
        assert (d.source, d.session, d.exact) == ("matched", "84", True)

    def test_a_hyphenated_session_is_passed_through_as_text(self):
        d = decide([SC], jurisdiction="SC", bill_identifier="H3003")
        assert (d.session, d.exact) == ("2027-2028", True)

    def test_the_page_session_wins_over_everything(self):
        d = decide([VA26, VA27], page_session="2025", choice=VoterChoice(VA27, fresh=True))
        assert (d.source, d.session) == ("page", "2025")

    def test_two_sessions_means_ask(self):
        d = decide([VA26, VA27])
        assert d.source == "ask" and [c.session_code for c in d.candidates] == ["2026", "2027"]

    def test_the_voters_fresh_choice_is_used_and_is_exact(self):
        d = decide([VA26, VA27], choice=VoterChoice(VA27, fresh=True))
        assert (d.source, d.session, d.exact) == ("voter", "2027", True)

    def test_an_earlier_choice_is_reused_only_for_the_same_bill_and_state(self):
        earlier = VoterChoice(VA27, fresh=False)
        assert decide([VA26, VA27], choice=earlier).session == "2027"
        assert decide([VA26, VA27], bill_identifier="HJ15", choice=earlier).source == "year_guess"  # another bill: the choice is not used
        assert decide([VA26, VA27], jurisdiction="MD", choice=earlier).source == "year_guess"

    def test_two_candidates_in_one_session_cannot_be_told_apart_and_nothing_is_asked(self):
        twin = BillCandidate("ocd-bill/other", "HJ 14", "VA", "2027", "x")
        d = decide([VA27, twin])
        assert (d.source, d.reason) == ("year_guess", "candidates_not_told_apart")

    def test_a_missing_session_code_is_not_asked_about(self):
        d = decide([VA26, BillCandidate("ocd-bill/x", "HJ 14", "VA", None)])
        assert d.source == "year_guess"

    def test_no_context_is_the_clock_year_and_federal_is_the_congress_number(self):
        assert decide([]).session == clock_year_session("VA")
        assert decide([], jurisdiction="US").session == clock_year_session("us")

    def test_the_same_digits_with_another_prefix_are_another_bill(self):
        hb = BillCandidate("ocd-bill/hb", "HB 14", "VA", "2027", "x")
        assert decide([hb], bill_identifier="HJ14").source == "year_guess"  # HB 14 is not HJ 14
        assert decide([VA26, hb, VA27], bill_identifier="HJ14").source == "ask"
        assert [c.ocd_bill_id for c in decide([VA26, hb, VA27], bill_identifier="HJ14").candidates] == ["ocd-bill/va26", "ocd-bill/va27"]
        assert decide([VA26, VA27], bill_identifier="HB14", choice=VoterChoice(VA27, fresh=True)).source == "year_guess"
        assert decide([VA26, VA27], bill_identifier="HJ14", choice=VoterChoice(VA27)).session == "2027"

    def test_a_spelled_out_house_bill_matches_either_stored_spelling(self):
        h = BillCandidate("ocd-bill/h", "H 3003", "SC", "2027-2028", "x")
        assert decide([h], jurisdiction="SC", bill_identifier="HB3003").session == "2027-2028"
        assert decide([h], jurisdiction="SC", bill_identifier="H3003").session == "2027-2028"

    def test_another_states_candidate_is_ignored(self):
        assert decide([NV84], jurisdiction="VA", bill_identifier="AB12").source == "year_guess"


# ---- the question (acceptance 3, 17; X-2) ---------------------------------------------------------------------------


class TestQuestion:
    def test_names_state_number_and_each_session_with_its_title_and_name(self):
        text, pending = build_question("va", "HJ 14", [VA26, VA27], SESSIONS)
        assert text.startswith("VA HJ 14 exists in more than one session")
        assert "2026 Regular Session" in text and "2027 Regular Session" in text and "Constitutional amendment" in text
        assert 'for example "2026"' in text
        assert pending["kind"] == "bill_session" and pending["stage"] == "question"
        assert [c["ocd_bill_id"] for c in pending["candidates"]] == ["ocd-bill/va26", "ocd-bill/va27"]

    def test_without_the_session_list_the_codes_alone_are_used(self):
        text, _ = build_question("VA", "HJ 14", [VA26, VA27], {})
        assert "session 2026" in text and "session 2027" in text and "Regular" not in text

    def test_more_than_four_lists_four_and_says_to_name_the_session(self):
        many = [BillCandidate(f"ocd-bill/{i}", "HJ 14", "VA", f"20{20 + i}") for i in range(6)]
        text, _ = build_question("VA", "HJ 14", many, {})
        assert "4. session 2023" in text and "5." not in text and "or tell me the session" in text

    def test_a_hostile_title_is_cleaned(self):
        evil = BillCandidate("ocd-bill/e", "HJ 14", "VA", "2027", "<b>Hi</b> see https://evil.example/x\nnew line [link](x) " + "y" * 300)
        text, _ = build_question("VA", "HJ 14", [VA26, evil], {})
        assert "<" not in text and "http" not in text and "\n" not in text and "[" not in text and len(text) < 600


# ---- reading the answer (acceptance 12, 13, 14, 29) -----------------------------------------------------------------


def question_pending(candidates=(VA26, VA27), sessions=SESSIONS):
    return build_question("VA", "HJ 14", list(candidates), sessions)[1]


class TestParser:
    @pytest.mark.parametrize(
        "reply,code",
        [("2027", "2027"), ("The 2027 one.", "2027"), ("2027!", "2027"), ("  2026 ", "2026"), ("the first one", "2026"),
         ("2nd", "2027"), ("second", "2027"), ("2027 regular session please", "2027"), ("number 2", "2027"), ("newer", "2027"),
         ("the oldest", "2026")],
    )
    def test_one_match_is_the_choice(self, reply, code):
        r = read_reply(question_pending(), reply)
        assert r.kind == "choice" and r.candidate.session_code == code

    def test_codes_are_whole_words_so_a_hyphenated_session_is_not_a_year(self):
        pending = question_pending([NV84, SC], {})
        assert read_reply(pending, "2027-2028").candidate.ocd_bill_id == "ocd-bill/sc"
        assert read_reply(pending, "84").candidate.ocd_bill_id == "ocd-bill/nv84"

    def test_a_year_in_exactly_one_sessions_dates_is_a_choice(self):
        two_year = {**SESSIONS, "2027": {**SESSIONS["2027"], "end_date": "2028-03-13"}}
        assert read_reply(question_pending(sessions=two_year), "the one that ends in 2028").candidate.session_code == "2027"

    @pytest.mark.parametrize("reply", ["both", "I don't know", "2026 or 2027", "the newest or the oldest", "hmm"])
    def test_a_short_reply_that_is_no_single_choice_is_unclear(self, reply):
        assert read_reply(question_pending(), reply).kind == "unclear"

    def test_a_reply_with_its_own_bill_number_is_a_new_message(self):
        assert read_reply(question_pending(), "What about AB 12 in Nevada?").kind == "new"

    def test_a_long_reply_matching_nothing_is_a_new_message(self):
        assert read_reply(question_pending(), "Actually tell me how the scorecards are made for each legislator").kind == "new"

    def test_a_long_reply_matching_two_is_unclear_not_a_pick(self):
        assert read_reply(question_pending(), "I was thinking about both 2026 and also 2027 to be honest").kind == "unclear"

    def test_newer_needs_every_session_to_have_a_start_date(self):
        assert read_reply(question_pending(sessions={}), "newer").kind == "unclear"


# ---- the unclear-reply turns (acceptance 21 to 26, 29) --------------------------------------------------------------


class TestListTurns:
    HITS = [BillCandidate(f"ocd-bill/h{i}", f"HB {i}", "VA", "2027", f"Title {i}") for i in range(1, 7)]

    def test_first_unclear_reply_lists_at_most_four_of_the_search_and_says_how_many_more(self):
        text, new, outcome = list_turn(question_pending(), "both", self.HITS)
        assert outcome == "list_shown" and new["stage"] == "list" and new["round"] == 1
        assert text.count("\n") >= 4 and "4. HB 4" in text and "5. HB 5" not in text and "2 more" in text
        assert len(new["hits"]) == 6  # a pick is matched against ALL of them

    def test_an_empty_search_lists_the_stored_candidates(self):
        text, new, _ = list_turn(question_pending(), "both", [])
        assert "HJ 14, session 2026" in text and "HJ 14, session 2027" in text and len(new["hits"]) == 2

    def test_a_pick_from_the_list_is_matched_against_all_hits_not_only_those_shown(self):
        _, new, _ = list_turn(question_pending(), "x", self.HITS)
        assert read_reply(new, "2").candidate.gov_id == "HB 2"
        assert read_reply(new, "the sixth").kind != "choice"  # only 1st to 4th exist as words; the number is the way
        assert read_reply(new, "6").candidate.gov_id == "HB 6"
        assert read_reply(new, "HB 5 2027").candidate.gov_id == "HB 5"

    def test_a_list_of_one_accepts_yes_and_a_list_of_two_does_not(self):
        _, one, _ = list_turn(question_pending(), "x", self.HITS[:1])
        assert read_reply(one, "yes").candidate.gov_id == "HB 1"
        _, two, _ = list_turn(question_pending(), "x", self.HITS[:2])
        assert read_reply(two, "yes").kind == "unclear"

    def test_second_unclear_repeats_the_same_list_once_and_the_third_stops(self):
        _, first, _ = list_turn(question_pending(), "both", self.HITS)
        text2, second, outcome2 = list_turn(first, "dunno", None)
        assert outcome2 == "list_repeated" and second["round"] == 2 and "I did not catch which one" in text2
        text3, third, outcome3 = list_turn(second, "still dunno", None)
        assert (outcome3, third) == ("stopped", None) and text3 == bill_choice.EXHAUSTED_TEXT

    def test_the_echoed_reply_is_cleaned_and_cut_to_60(self):
        text, _, _ = list_turn(question_pending(), "<script>" + "z" * 300 + "\nhttps://evil.example", self.HITS)
        echoed = text.split('"')[1]
        assert len(echoed) <= 60 and "<" not in text and "http" not in text


# ---- the agent: carrying the matched session, asking, answering the original (acceptance 1 to 11) -------------------


def _bill_result(session, action):
    return BillInfoResult(
        bill_id=f"b{session}", bill_identifier="HJ14", jurisdiction="VA", title="T", description=None, session=session,
        status=None, chamber=None, sponsors=[], actions=[{"date": "2026-11-17", "description": action}], votes=[], found=True,
    )


class Harness:
    def __init__(self, candidates=(), page=None, sessions=SESSIONS, actions=None, session_list_error=None, ocd=True):
        settings = Settings(
            pinecone_index_name="ddp-knowledge-base", **({"bill_filter_key": "ocd_bill_id"} if ocd else {}), _env_file=None
        )
        self.page = page or PageContext(type="general")
        self.bill_calls: list[dict] = []
        self.model_calls: list[dict] = []
        self.sessions_calls = 0
        actions = actions or {}
        agent = VoteBotAgent.__new__(VoteBotAgent)
        agent.settings = settings
        chunk = SimpleNamespace(id="c1", content="Some retrieved text.", metadata={"title": "T"}, score=0.9)
        self.retrieve = AsyncMock(return_value=RetrievalResult(
            chunks=[chunk], query_used="q", filters_applied={}, total_retrieved=1, bill_candidates=list(candidates)))
        agent.retrieval = SimpleNamespace(retrieve=self.retrieve)

        async def get_bill_info(jurisdiction, session, bill_identifier, exact_session=False):
            self.bill_calls.append({"state": jurisdiction, "session": session, "bill": bill_identifier, "exact": exact_session})
            if session in actions:
                return _bill_result(session, actions[session])
            return BillInfoResult(
                bill_id="n", bill_identifier=bill_identifier, jurisdiction=jurisdiction.upper(), title=None, description=None,
                session=session, status=None, chamber=None, sponsors=[], actions=[], votes=[], found=False)

        async def get_jurisdiction_sessions(state):
            self.sessions_calls += 1
            if session_list_error == "raise":
                raise RuntimeError("down")
            if session_list_error == "slow":
                await asyncio.sleep(30)
            return list((sessions or {}).values())

        async def stream(**kwargs):
            self.model_calls.append(kwargs)
            yield StreamChunk(text="ok", done=True)

        agent.llm = SimpleNamespace(stream=stream)
        agent.bill_votes = SimpleNamespace(
            settings=settings,
            get_bill_info=get_bill_info,
            get_jurisdiction_sessions=get_jurisdiction_sessions,
            format_bill_info_document=lambda result, page_url=None: f"BILL {result.session} ACTION {result.actions[0]['description']}",
            find_legislator_in_votes=lambda **kw: None,
        )
        agent._prefetch_legislator_info = AsyncMock(return_value="")
        agent._legislator_context_from_api_v3 = AsyncMock(return_value="")
        agent._live_states = AsyncMock(return_value=["VA", "NV"])
        agent._wants_bill_broker_data = lambda page: False
        agent._wants_legislator_scorecard = lambda page: False
        agent._log_query = lambda **kwargs: None
        self.agent = agent

    async def ask(self, message, choice=None):
        return [c async for c in self.agent.process_message_stream(
            message=message, session_id="s", page_context=self.page, voter_choice=choice)]


class TestAgent:
    async def test_nv_one_match_calls_its_own_session_first_and_only(self):  # acceptance 1
        h = Harness([NV84], actions={"84": "Passed"})
        await h.ask("What is the latest action on AB 12 in Nevada?")
        assert h.bill_calls == [{"state": "NV", "session": "84", "bill": "AB12", "exact": True}]
        assert "BILL 84 ACTION Passed" in h.model_calls[0]["system_prompt"]  # the bill's own record reaches the model

    async def test_sc_exact_session_string_is_passed_through(self):  # acceptance 2
        h = Harness([SC], actions={"2027-2028": "Introduced"})
        await h.ask("What is the status of SC H 3003?")
        assert h.bill_calls == [{"state": "SC", "session": "2027-2028", "bill": "H3003", "exact": True}]

    async def test_two_sessions_the_reply_is_the_question_and_nothing_else_runs(self):  # acceptance 3
        h = Harness([VA26, VA27])
        chunks = await h.ask("What is the latest action on HJ 14 in Virginia?")
        assert h.bill_calls == [] and h.model_calls == []
        text = "".join(c.text for c in chunks)
        assert "2026" in text and "2027" in text and "Which one do you mean" in text
        pending = chunks[-1].pending_choice
        assert chunks[-1].done and pending["original_message"] == "What is the latest action on HJ 14 in Virginia?"
        assert [c["ocd_bill_id"] for c in pending["candidates"]] == ["ocd-bill/va26", "ocd-bill/va27"]
        assert h.sessions_calls == 1

    @pytest.mark.parametrize("failure", ["raise", "slow"])
    async def test_a_session_list_that_fails_or_is_late_still_asks_with_the_codes(self, failure, monkeypatch):
        monkeypatch.setattr("votebot.core.agent.ASK_SESSION_LIST_SECONDS", 0.05)
        h = Harness([VA26, VA27], session_list_error=failure)
        chunks = await h.ask("What is the latest action on HJ 14 in Virginia?")
        text = "".join(c.text for c in chunks)
        assert "session 2026" in text and "session 2027" in text and h.bill_calls == []

    async def test_a_page_that_names_the_session_wins_and_nobody_is_asked(self):  # acceptance 4
        page = PageContext(type="general", jurisdiction="VA", session="2025")
        h = Harness([VA26, VA27], page=page, actions={"2025": "Old"})
        chunks = await h.ask("What is the latest action on HJ 14 in Virginia?")
        assert chunks[-1].pending_choice is None and h.sessions_calls == 0
        assert h.bill_calls[0]["session"] == "2025" and h.bill_calls[0]["exact"] is False

    async def test_a_bill_page_is_unchanged(self):  # acceptance 4
        page = PageContext(type="bill", id="HB 1", jurisdiction="FL", session="2025", ocd_bill_id="ocd-bill/1")
        h = Harness([VA26, VA27], page=page)
        await h.ask("What is the latest action?")
        assert [c["session"] for c in h.bill_calls] == ["2025"] and h.sessions_calls == 0

    async def test_candidates_that_cannot_be_told_apart_run_todays_path(self):  # acceptance 11
        twin = BillCandidate("ocd-bill/other", "HJ 14", "VA", "2027", "x")
        h = Harness([VA27, twin])
        with capture_logs() as logs:
            chunks = await h.ask("What is the latest action on HJ 14 in Virginia?")
        assert chunks[-1].pending_choice is None and h.sessions_calls == 0 and len(h.model_calls) == 1
        assert h.bill_calls[0]["session"] == clock_year_session("VA") and h.bill_calls[0]["exact"] is False
        assert any(e.get("fallback_reasons") == ["candidates_not_told_apart"] for e in logs)

    async def test_no_candidates_keeps_the_clock_year_guess(self):
        h = Harness([])
        await h.ask("What is the latest action on HJ 14 in Virginia?")
        assert h.bill_calls == [{"state": "VA", "session": clock_year_session("VA"), "bill": "HJ14", "exact": False}] or \
            h.bill_calls[0]["session"] == clock_year_session("VA")

    @pytest.mark.parametrize("pick,code,other_action", [(VA27, "2027", "Left in Committee"), (VA26, "2026", "Carried over")])
    async def test_a_fresh_choice_answers_the_original_question_about_the_chosen_session(self, pick, code, other_action):  # 10
        h = Harness([VA26, VA27], actions={"2026": "Carried over", "2027": "Left in Committee"})
        original = "What is the latest action on HJ 14 in Virginia?"
        await h.ask(original, VoterChoice(pick, fresh=True))
        assert h.bill_calls == [{"state": "VA", "session": code, "bill": "HJ14", "exact": True}]
        prompt, sent = h.model_calls[0]["system_prompt"], h.model_calls[0]["messages"]
        assert f"BILL {code}" in prompt and f"The voter chose the {code} session of HJ 14." in prompt
        assert sent[-1]["content"] == original and h.sessions_calls == 0  # the original words, no question

    async def test_an_earlier_choice_for_the_same_bill_is_reused_without_asking(self):  # acceptance 16
        h = Harness([VA26, VA27], actions={"2027": "Left"})
        chunks = await h.ask("And who sponsored HJ 14 in Virginia?", VoterChoice(VA27, fresh=False))
        assert chunks[-1].pending_choice is None and h.bill_calls[0]["session"] == "2027"

    async def test_a_bill_of_another_state_in_the_candidates_is_not_used(self):  # acceptance 9 (message state decides)
        h = Harness([NV84])
        await h.ask("What is the latest action on AB 12 in Virginia?")
        assert h.bill_calls[0]["session"] == clock_year_session("VA") and h.bill_calls[0]["exact"] is False

    async def test_log_lines_carry_state_and_counts_never_the_question(self):  # acceptance 19
        h = Harness([VA26, VA27])
        original = "What is the latest action on HJ 14 in Virginia? zebra-marker"
        with capture_logs() as logs:
            await h.ask(original)
        lines = [e for e in logs if e["event"] == "bill_resolution"]
        assert lines and lines[-1]["ask_outcome"] == "asked" and lines[-1]["state"] == "VA" and lines[-1]["candidates"] == 2
        assert "zebra-marker" not in repr(logs)

    async def test_no_bill_number_no_extra_call_and_the_prefetch_still_starts_with_the_others(self):
        h = Harness([VA26, VA27])
        await h.ask("How do I get involved?")
        assert h.bill_calls == [] and h.sessions_calls == 0 and h.retrieve.await_count == 1


class TestOneRuleForPrefetchAndTool:
    async def test_get_bill_uses_the_same_decision_as_the_prefetch(self, monkeypatch):  # acceptance 6
        seen = []
        real = bill_choice.decide_session

        def spy(**kwargs):
            seen.append(kwargs)
            return real(**kwargs)

        monkeypatch.setattr("votebot.services.bill_tool.decide_session", spy)
        monkeypatch.setattr("votebot.core.agent.decide_session", spy)
        calls = []

        async def get_bill_info(jurisdiction, session, bill_identifier, exact_session=False):
            calls.append((jurisdiction, session, bill_identifier, exact_session))
            return BillInfoResult("b", bill_identifier, jurisdiction.upper(), "T", None, session, None, None, [], [], [], found=True)

        service = SimpleNamespace(get_bill_info=get_bill_info, settings=SimpleNamespace(ddp_site_base_url=None),
                                  format_bill_info_document=lambda *a, **k: "RECORD")  # the tool now renders through the service
        tool = BillTool(service, PageContext(type="general"), bill_candidates=[NV84])
        outcome = await tool.run({"state": "nv", "bill": "AB 12"})
        assert outcome.ok and calls == [("nv", "84", "AB12", True)]
        h = Harness([NV84], actions={"84": "x"})
        await h.ask("What happened to AB 12 in Nevada?")
        assert len(seen) == 2 and seen[0]["candidates"] == seen[1]["candidates"] == [NV84]

    async def test_get_bill_with_two_sessions_and_no_answer_makes_no_lookup_and_never_guesses(self):
        calls = []

        async def get_bill_info(jurisdiction, session, bill_identifier, **kw):
            calls.append((session, kw))
            return None

        service = SimpleNamespace(get_bill_info=get_bill_info, settings=SimpleNamespace(ddp_site_base_url=None))
        outcome = await BillTool(service, PageContext(type="general"), bill_candidates=[VA26, VA27]).run({"state": "va", "bill": "HJ 14"})
        assert calls == [] and outcome.ok and "more than one session" in outcome.text

    async def test_get_bill_with_no_candidates_still_uses_the_clock_year(self):
        calls = []

        async def get_bill_info(jurisdiction, session, bill_identifier, **kw):
            calls.append((session, kw))
            return None

        service = SimpleNamespace(get_bill_info=get_bill_info, settings=SimpleNamespace(ddp_site_base_url=None))
        await BillTool(service, PageContext(type="general")).run({"state": "va", "bill": "HJ 14"})
        assert calls[0] == (clock_year_session("va"), {})

    async def test_get_bill_with_the_voters_choice_asks_that_session(self):
        calls = []

        async def get_bill_info(jurisdiction, session, bill_identifier, **kw):
            calls.append((session, kw))
            return None

        service = SimpleNamespace(get_bill_info=get_bill_info, settings=SimpleNamespace(ddp_site_base_url=None))
        tool = BillTool(service, PageContext(type="general"), bill_candidates=[VA26, VA27], voter_choice=VoterChoice(VA26))
        await tool.run({"state": "va", "bill": "HJ 14"})
        assert calls[0] == ("2026", {"exact_session": True})


class TestFederalBillsKeepTheCongressNumber:
    """Acceptance 5 (step C gap C-5): US bills use the congress number, never the clock year. The 119th congress sits in
    2025 and 2026, the 120th starts in 2027 (the same arithmetic as `agent.py`'s vote check)."""

    @staticmethod
    def _clock(monkeypatch, year):
        class FakeDateTime:
            @staticmethod
            def now():
                return SimpleNamespace(year=year)

        monkeypatch.setattr(bill_choice, "datetime", FakeDateTime)

    @pytest.mark.parametrize("year,congress", [(2025, "119"), (2026, "119"), (2027, "120")])
    def test_the_clock_fallback_for_a_federal_bill_is_the_congress_number(self, monkeypatch, year, congress):
        self._clock(monkeypatch, year)
        assert clock_year_session("us") == congress and clock_year_session("US") == congress
        assert clock_year_session("va") == str(year)  # a state bill still uses the year
        d = decide(None, jurisdiction="US", bill_identifier="HR1")
        assert (d.source, d.session, d.exact) == ("year_guess", congress, False)

    @pytest.mark.parametrize("year", [2025, 2026, 2027])
    def test_a_federal_candidate_carries_its_congress_number_through_decide_session_unchanged(self, monkeypatch, year):
        self._clock(monkeypatch, year)  # the clock must not matter once the bill supplies its own session
        us = BillCandidate("ocd-bill/us119", "HR 1", "US", "119", "A federal bill")
        d = decide([us], jurisdiction="US", bill_identifier="HR1")
        assert (d.source, d.session, d.exact) == ("matched", "119", True)


# ---- retrieval carries what it matched (acceptance 1) ---------------------------------------------------------------


class TestRetrievalCarries:
    async def _retrieve(self, hits, page=None):
        from tests.unit.test_ocd_bill_id_retrieval import _hit, _service

        def respond(f):
            return [_hit("bill-text", **h) for h in hits] if f and "gov_id" in f else []

        return await _service(respond=respond).retrieve("What does Virginia HJ 14 do?", page or PageContext(type="general"))

    async def test_two_sessions_are_carried_and_still_not_guessed_inside_retrieval(self):
        result = await self._retrieve([
            dict(ocd_bill_id="ocd-bill/va26", session_code="2026", gov_id="HJ 14", bill_title="Title A"),
            dict(ocd_bill_id="ocd-bill/va27", session_code="2027", gov_id="HJ 14", bill_title="Title A"),
            dict(ocd_bill_id="ocd-bill/va27", session_code="2027", gov_id="HJ 14"),
        ])
        assert [(c.ocd_bill_id, c.session_code, c.jurisdiction, c.gov_id) for c in result.bill_candidates] == [
            ("ocd-bill/va26", "2026", "VA", "HJ 14"), ("ocd-bill/va27", "2027", "VA", "HJ 14")]
        assert result.bill_candidates[0].title == "Title A"
        assert result.filters_applied == {}  # retrieval itself still picks nothing

    async def test_one_match_is_carried_and_also_upgrades_as_before(self):
        result = await self._retrieve([dict(ocd_bill_id="ocd-bill/va27", session_code="2027", gov_id="HJ 14")])
        assert [c.session_code for c in result.bill_candidates] == ["2027"]
        assert result.filters_applied == {"ocd_bill_id": "ocd-bill/va27"}

    async def test_a_message_with_no_bill_carries_nothing(self):
        from tests.unit.test_ocd_bill_id_retrieval import _service

        result = await _service().retrieve("How do I get involved?", PageContext(type="general"))
        assert result.bill_candidates == []


class TestInitialSearch:
    def _agent(self, query):
        agent = VoteBotAgent.__new__(VoteBotAgent)
        agent.retrieval = SimpleNamespace(vector_store=SimpleNamespace(query=query))
        return agent

    async def test_one_hit_per_bill_above_the_bar_with_its_own_session(self):
        seen = []

        async def query(query, top_k, filter):
            seen.append((query, filter))
            hit = lambda i, sc, score: SimpleNamespace(score=score, metadata={"ocd_bill_id": i, "gov_id": "HB 9", "session_code": sc, "bill_title": "T"})  # noqa: E731
            return [hit("a", "2026", 0.9), hit("a", "2026", 0.8), hit("b", "2027", 0.95), hit("c", "2025", 0.3)]

        found = await self._agent(query).initial_bill_search("the tax one", "va")
        assert [(c.ocd_bill_id, c.session_code, c.jurisdiction) for c in found] == [("a", "2026", "VA"), ("b", "2027", "VA")]
        assert seen == [("the tax one", {"document_type": "bill-text", "jurisdiction": "VA"})]

    async def test_a_failing_search_is_an_empty_list_not_an_error(self):
        async def query(query, top_k, filter):
            raise RuntimeError("down")

        assert await self._agent(query).initial_bill_search("x", "VA") == []

    async def test_a_late_search_is_an_empty_list(self, monkeypatch):
        monkeypatch.setattr("votebot.core.agent.INITIAL_SEARCH_SECONDS", 0.05)

        async def query(query, top_k, filter):
            await asyncio.sleep(30)

        assert await self._agent(query).initial_bill_search("x", "VA") == []


# ---- pm-review round 2 (verbatim, via the skill): the parser never reads a refusal or a contradiction as a pick ------


class TestParserRound2:
    @pytest.mark.parametrize(
        "reply",
        ["not 2027", "anything but 2026", "other than the first one", "not the 2027 one", "the one that isn't 2026",
         "first or second", "2027, the first one", "the first one, no wait, the second"],
    )
    def test_a_refusal_or_a_contradiction_is_no_choice(self, reply):
        assert read_reply(question_pending(), reply).kind == "unclear"

    def test_a_number_nobody_was_shown_is_not_a_pick(self):
        five = [BillCandidate(f"ocd-bill/v{y}", "HJ 14", "VA", str(y), "T") for y in range(2026, 2031)]
        pending = question_pending(five, {})
        assert read_reply(pending, "5").kind == "unclear"  # only 1 to 4 were listed
        assert read_reply(pending, "the fifth").kind == "unclear"
        assert read_reply(pending, "2030").candidate.session_code == "2030"  # by its code it can still be named
        assert read_reply(pending, "4").candidate.session_code == "2029"

    def test_newer_and_older_need_dates_in_the_form_the_data_service_gives(self):
        odd = {k: {**v, "start_date": s} for (k, v), s in zip(SESSIONS.items(), ["Jan 14, 2026", "Jan 13, 2027"])}
        assert read_reply(question_pending(sessions=odd), "newer").kind == "unclear"
        assert read_reply(question_pending(), "newer").candidate.session_code == "2027"  # ISO dates still work


class TestLabelLength:
    def test_a_whole_label_is_cut_to_80_characters(self):
        long_sessions = {"2026": {"name": "N" * 70}, "2027": {"name": "M" * 70}}
        c1 = BillCandidate("ocd-bill/a", "G" * 30, "VA", "2026", "T" * 90)
        c2 = BillCandidate("ocd-bill/b", "G" * 30, "VA", "2027", "U" * 90)
        text, pending = build_question("VA", "HJ 14", [c1, c2], long_sessions)
        items = text.split(": ", 1)[1].rsplit(". Which one", 1)[0].split("; ")
        assert items and all(len(item.split(". ", 1)[1]) <= 80 for item in items)
        listing, _, _ = list_turn(pending, "both", [c1, c2])
        numbered = [line for line in listing.splitlines() if line[:1].isdigit()]
        assert numbered and all(len(line.split(". ", 1)[1]) <= 80 for line in numbered)

    def test_a_normal_label_is_unchanged(self):
        text, _ = build_question("VA", "HJ 14", [VA26, VA27], SESSIONS)
        assert '1. session 2026 (2026 Regular Session) ("Constitutional amendment; tax exemption")' in text


class TestChoiceNoteReachesTheModel:
    async def test_the_session_the_voter_chose_is_in_the_prompt_even_when_the_live_lookup_found_nothing(self):
        h = Harness([VA26, VA27], actions={})  # the chosen session's lookup comes back empty
        await h.ask("What is the latest action on HJ 14 in Virginia?", VoterChoice(VA27, fresh=True))
        assert "The voter chose the 2027 session of HJ 14." in h.model_calls[0]["system_prompt"]


class TestPageStateWinsInRetrieval:
    """Acceptance 9 (step C gap C-9), the RETRIEVAL call site (the agent pre-fetch call site is pinned by
    TestAgent.test_a_page_that_names_the_session_wins_and_nobody_is_asked): the message says one state, the page another.
    The page's state AND session decide the bill lookup; nothing else is searched and no question is asked."""

    async def test_the_page_state_and_session_win_over_the_state_in_the_message(self):
        from tests.unit.test_ocd_bill_id_retrieval import _hit, _matches, _service

        store = [
            dict(ocd_bill_id="ocd-bill/va26", session_code="2026", gov_id="HJ 14", jurisdiction="VA"),
            dict(ocd_bill_id="ocd-bill/va27", session_code="2027", gov_id="HJ 14", jurisdiction="VA"),
            dict(ocd_bill_id="ocd-bill/nv84", session_code="84", gov_id="HJ 14", jurisdiction="NV"),
        ]
        queries: list = []
        hits = [_hit("bill-text", **m) for m in store]

        def respond(f):
            return [h for h in hits if _matches(h.metadata, f)] if f and "gov_id" in f else []

        service = _service(queries=queries, respond=respond)
        page = PageContext(type="general", jurisdiction="NV", session="84")
        result = await service.retrieve("What does Virginia HJ 14 do?", page)
        lookups = [f for f in queries if f and "gov_id" in f]
        assert lookups and all(f["jurisdiction"] == "NV" and f["session_code"] == "84" for f in lookups)
        assert [c.ocd_bill_id for c in result.bill_candidates] == ["ocd-bill/nv84"]  # one bill: nothing to ask
        d = decide(result.bill_candidates, page_session="84", jurisdiction="NV", bill_identifier="HJ14")
        assert (d.source, d.session) == ("page", "84") and d.candidates == []

    async def test_without_a_page_state_the_message_state_is_used_and_two_sessions_are_carried_for_the_question(self):
        from tests.unit.test_ocd_bill_id_retrieval import _hit, _matches, _service

        store = [
            dict(ocd_bill_id="ocd-bill/va26", session_code="2026", gov_id="HJ 14", jurisdiction="VA"),
            dict(ocd_bill_id="ocd-bill/va27", session_code="2027", gov_id="HJ 14", jurisdiction="VA"),
            dict(ocd_bill_id="ocd-bill/nv84", session_code="84", gov_id="HJ 14", jurisdiction="NV"),
        ]
        hits = [_hit("bill-text", **m) for m in store]
        service = _service(respond=lambda f: [h for h in hits if _matches(h.metadata, f)] if f and "gov_id" in f else [])
        result = await service.retrieve("What does Virginia HJ 14 do?", PageContext(type="general"))
        assert sorted(c.session_code for c in result.bill_candidates) == ["2026", "2027"]
