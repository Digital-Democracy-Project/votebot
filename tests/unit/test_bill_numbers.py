"""VOTEBOT-91: the one shared bill-number reader (utils/bill_numbers.py).

Four groups: every real 2027 shape per state, a differential against what the old per-file readers returned
(tests/unit/bill_number_fixtures/bill_number_baseline.json, recorded on origin/main 3a14465 BEFORE the change), the lone-word guard, and
the look-up filter. The corpus is tests/unit/bill_number_fixtures/bill_number_corpus.json.
"""

import json
import pathlib
from types import SimpleNamespace

import pytest

from tests.unit.test_ocd_bill_id_retrieval import _hit, _service
from votebot.core.agent import VoteBotAgent
from votebot.core.retrieval import PageContext
from votebot.utils.bill_numbers import BILL_PREFIXES, find_bill_reference, has_bill_reference
from votebot.utils.intent import classify_primary_intent

DATA = pathlib.Path(__file__).parent / "bill_number_fixtures"
BASELINE = json.loads((DATA / "bill_number_baseline.json").read_text())["rows"]

AGENT = VoteBotAgent.__new__(VoteBotAgent)
AGENT.settings = SimpleNamespace(bill_votes_tool_enabled=True, bill_votes_rag_confidence_threshold=0.4)
SERVICE = _service()


# (state, what the voter types, prefix, number, state the retrieval reader names (lower case) or None)
SHAPES = [
    ("TX", "TX HB 1", "HB", "1", "tx"), ("TX", "tx hb 1", "HB", "1", "tx"), ("TX", "hb1", "HB", "1", None),
    ("TX", "H.B. 1", "HB", "1", None), ("TX", "House Bill 1", "HB", "1", None), ("TX", "TX SB 1", "SB", "1", "tx"),
    ("TX", "TX HJR 1", "HJR", "1", "tx"), ("TX", "House Joint Resolution 1", "HJR", "1", None),
    ("TX", "TX SCR 1", "SCR", "1", "tx"), ("TX", "Senate Concurrent Resolution 1", "SCR", "1", None),
    ("MO", "MO HB 123", "HB", "123", "mo"), ("MO", "MO HJR 1", "HJR", "1", "mo"),
    ("MO", "House Joint Resolution 1 in Missouri", "HJR", "1", "mo"),
    ("VA", "VA HB 1", "HB", "1", "va"), ("VA", "va hj 1", "HJ", "1", "va"), ("VA", "House Joint 1 in Virginia", "HJ", "1", "va"),
    ("NV", "NV SB 1", "SB", "1", "nv"), ("NV", "NV SJR 1", "SJR", "1", "nv"),
    ("NV", "Senate Joint Resolution 1 Nevada", "SJR", "1", "nv"), ("NV", "NV AB 1", "AB", "1", "nv"),
    ("NV", "Assembly Bill 12 in Nevada", "AB", "12", "nv"), ("NV", "NV AJR 1", "AJR", "1", "nv"),
    ("NV", "Assembly Joint Resolution 1 Nevada", "AJR", "1", "nv"),
    ("WA", "WA HB 1001", "HB", "1001", "wa"), ("WA", "WA SB 5001", "SB", "5001", "wa"), ("WA", "WA HJM 4001", "HJM", "4001", "wa"),
    ("WA", "House Joint Memorial 4001 Washington", "HJM", "4001", "wa"),
    ("FL", "FL HB 1", "HB", "1", "fl"), ("FL", "fl hb 12", "HB", "12", "fl"), ("FL", "FL SB 12", "SB", "12", "fl"),
    ("FL", "HB 5601E", "HB", "5601E", None),
    ("CA", "CA SB 11", "SB", "11", "ca"), ("CA", "CA AB 1", "AB", "1", "ca"),
    ("CA", "Assembly Bill 12 California", "AB", "12", "ca"), ("CA", "CA ACR 1", "ACR", "1", "ca"),
    ("CA", "Assembly Concurrent Resolution 1 California", "ACR", "1", "ca"),
    ("SC", "SC S. 1", "S", "1", "sc"), ("SC", "SC H. 3001", "H", "3001", "sc"), ("SC", "SC H 3001", "H", "3001", "sc"),
    ("SC", "H. 3001 in South Carolina", "H", "3001", "sc"), ("SC", "House Bill 3001 South Carolina", "HB", "3001", "sc"),
    ("SC", "Senate Bill 1 South Carolina", "SB", "1", "sc"),
    ("AR", "AR HB1011", "HB", "1011", "ar"), ("AR", "Arkansas SB3", "SB", "3", "ar"),
    ("AZ", "AZ HB2001", "HB", "2001", "az"), ("AZ", "az hb2001", "HB", "2001", "az"), ("AZ", "Arizona HCR 2001", "HCR", "2001", "az"),
    ("AZ", "Arizona HJR 2001", "HJR", "2001", "az"), ("AZ", "Arizona SCM 1001", "SCM", "1001", "az"),
    ("VT", "VT H 1", "H", "1", "vt"), ("VT", "VT S. 5", "S", "5", "vt"),
    ("MT", "MT HB 5", "HB", "5", "mt"), ("TN", "TN HB 1", "HB", "1", "tn"), ("TN", "TN SB 2", "SB", "2", "tn"),
    ("IN", "IN HB 1001", "HB", "1001", "in"), ("IN", "Indiana SB 1", "SB", "1", "in"),
]


@pytest.mark.parametrize("state,typed,prefix,number,state_code", SHAPES, ids=[f"{s[0]}:{s[1]}" for s in SHAPES])
def test_every_real_shape_is_read_by_all_readers(state, typed, prefix, number, state_code):
    ref = find_bill_reference(typed)
    assert (ref.prefix, ref.number) == (prefix, number)
    # the retrieval reader (general-page look-up)
    info = SERVICE._extract_bill_from_query(typed)
    assert (info.bill_prefix, info.bill_number, info.jurisdiction) == (prefix, number, state_code)
    # the agent reader (history scan, pre-fetch) and the two triggers
    bill_id, agent_state = AGENT._extract_bill_from_text(typed)
    assert bill_id == f"{prefix}{number}"
    if state_code and typed != typed.lower():  # the agent names a state from capitals or a state name, never "tx hb 1"
        assert agent_state == state_code.upper()
    assert has_bill_reference(typed)
    assert AGENT._should_use_bill_votes_tool("explain " + typed, None, None) is True
    assert classify_primary_intent("general", typed) == "bill"


@pytest.mark.parametrize("text", ["H2O", "pure H2O is water", "the H1N1 flu", "vitamin H2", "H.R", "H", "Section H"])
def test_a_bare_h_needs_a_dot_or_space_before_the_number(text):
    assert find_bill_reference(text) is None and find_bill_reference(text, whole_word=False) is None


def test_montana_lc_is_a_draft_number_and_is_not_a_bill():
    assert find_bill_reference("MT LC 123") is None
    assert find_bill_reference("LC 123") is None


def test_senate_joint_resolution_is_not_a_senate_bill_and_assembly_is_read():
    assert find_bill_reference("Senate Joint Resolution 1").compact == "SJR1"
    assert find_bill_reference("House Joint Resolution 1").compact == "HJR1"
    assert find_bill_reference("Assembly Bill 12").compact == "AB12"
    assert find_bill_reference("House Resolution 5").compact == "HR5"


def test_stored_id_forms_are_all_offered_so_no_state_table_is_needed():
    # Arkansas/Arizona store "HB1011" without a space; South Carolina's House bills are "H 3001", not "HB 3001"
    assert find_bill_reference("AR HB1011").gov_id_forms == ["HB 1011", "HB1011", "H 1011", "H1011"]
    assert find_bill_reference("H. 3001").gov_id_forms == ["H 3001", "H3001", "HB 3001", "HB3001"]
    assert find_bill_reference("S. 1").gov_id_forms == ["S 1", "S1", "SB 1", "SB1"]
    assert find_bill_reference("HJM 4001").gov_id_forms == ["HJM 4001", "HJM4001"]
    assert find_bill_reference("House Bill 3001").gov_id_forms == ["HB 3001", "HB3001", "H 3001", "H3001"]
    assert find_bill_reference("Senate Bill 1").gov_id_forms == ["SB 1", "SB1", "S 1", "S1"]
    assert find_bill_reference("Assembly Bill 12").gov_id_forms == ["AB 12", "AB12"]


LONE_WORDS = ["in", "or", "me", "ok", "hi", "al", "ma", "ca", "mo", "nv", "sc", "ar", "az", "id", "la", "pa", "ne", "de",
              "co", "oh", "as", "is", "it"]


@pytest.mark.parametrize("word", LONE_WORDS)
def test_an_ordinary_word_never_becomes_a_state_or_a_bill(word):
    for text in (f"{word} 5", f"what is {word} 2027", f"tell me about {word} bills", f"{word}", f"how {word} 7th"):
        assert find_bill_reference(text) is None, text
        assert SERVICE._extract_bill_from_query(text) is None, text
        assert AGENT._extract_bill_from_text(text) == (None, None), text


@pytest.mark.parametrize("word", ["in", "or", "me", "ok", "hi", "al", "ma", "ca", "mo", "nv", "sc", "ar", "az"])
def test_a_lower_case_word_before_a_bill_is_not_a_state_for_the_agent(word):
    assert AGENT._extract_bill_from_text(f"who voted {word} hb 5") == ("HB5", None)


def test_every_prefix_is_in_the_one_table():
    # shapes the table must keep: the abbreviation of each spelled-out word reads the same as the words
    for prefix, words in BILL_PREFIXES:
        assert find_bill_reference(f"{prefix} 77").prefix == prefix
        assert find_bill_reference(f"{prefix}. 77").prefix == prefix
        if words:
            assert find_bill_reference(f"{words.title()} 77").prefix == prefix


MISREADS_FIXED = {"House Joint Resolution 1", "House Joint Resolution 1 in Missouri", "Senate Joint Resolution 1",
                  "Senate Joint Resolution 1 Nevada", "House Resolution 5", "Senate Resolution 7"}


@pytest.mark.parametrize("typed", sorted(BASELINE))
def test_differential_against_the_old_readers(typed):
    old = BASELINE[typed]
    info = SERVICE._extract_bill_from_query(typed)
    new_retrieval = [info.bill_prefix, info.bill_number, info.jurisdiction] if info else None
    new_agent = list(AGENT._extract_bill_from_text(typed))
    new_trigger = AGENT._should_use_bill_votes_tool("explain " + typed, None, None)
    new_intent = str(classify_primary_intent("general", typed))
    if typed in MISREADS_FIXED:
        assert new_retrieval[0] != old["retrieval"][0]  # was HB/SB, is now the real type
        return
    if old["retrieval"] is not None:
        assert new_retrieval == old["retrieval"]
        assert new_agent == old["agent"]
    else:
        # shapes the old reader never read: now read only if the table says so, and the state side is untouched
        assert (new_retrieval is None) == (find_bill_reference(typed) is None)
        assert new_agent[1] == old["agent"][1] or has_bill_reference(typed)
    if old["trigger"] and has_bill_reference(typed):  # a vote word alone no longer fires (VOTEBOT-114)
        assert new_trigger is True
    if old["intent"] == "bill":
        assert new_intent == "bill"
    if not has_bill_reference(typed):
        assert new_trigger is False  # no bill typed: no vote word or other word fires it (VOTEBOT-114)
        assert new_intent == old["intent"]


def test_the_old_pre_fetch_reads_stay_the_same():
    # the pre-fetch took the lower-cased message and the compact id: same ids for every shape it read before
    for typed, old in BASELINE.items():
        if old["prefetch"] is not None:
            assert find_bill_reference(typed, whole_word=False).compact == old["prefetch"], typed


@pytest.mark.asyncio
async def test_lookup_on_a_general_page_matches_the_stored_spellings():
    calls = []

    def respond(filter):
        calls.append(filter)
        return [_hit("bill-text", ocd_bill_id="ocd-bill/1", session_code="2027", gov_id="H 3001")]

    svc = _service(respond=respond)
    info = svc._extract_bill_from_query("House Bill 3001 in South Carolina")
    ctx = await svc._lookup_ocd_bill_context(info, PageContext(type="general", jurisdiction="SC"))
    assert calls[0]["gov_id"] == {"$in": ["HB 3001", "HB3001", "H 3001", "H3001"]}
    assert ctx.ocd_bill_id == "ocd-bill/1" and ctx.title == "HB 3001"
