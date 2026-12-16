"""VOTEBOT-116: legislator match needs full or last name (whole word); Congress.gov fallback has no 0-0 counts."""

import asyncio
from unittest.mock import AsyncMock

from votebot.config import Settings
from votebot.services.bill_votes import BillInfoResult, BillVote, BillVotesService, VoteRecord


def _service():
    return BillVotesService(Settings(_env_file=None))


def _vote(*records):
    return BillVote("v", "Passage", "passed", "2026-01-01", "senate", 1, 1, 0, list(records))


def test_first_name_alone_does_not_match_another_member():
    votes = [_vote(
        VoteRecord("a", "Ashley Hinson", "no", "R"),
        VoteRecord("b", "Moody (R-FL)", "yes", "R"),
        VoteRecord("c", "Ashleyanne Smith", "no", "D"),
    )]
    found = _service().find_legislator_in_votes("Ashley Moody", votes, "SB 1")
    assert len(found) == 1  # one member matched, not the other Ashleys (VOTEBOT-114: a list of every vote cast)
    assert found[0]["legislator"] == "Moody (R-FL)" and found[0]["vote"] == "yes"


def test_first_name_only_in_records_finds_nobody():
    votes = [_vote(VoteRecord("a", "Ashley Hinson", "no", "R"))]
    assert _service().find_legislator_in_votes("Ashley Moody", votes, "SB 1") is None


def test_last_name_is_a_whole_word():
    votes = [_vote(VoteRecord("a", "Mooney", "no", "R"), VoteRecord("b", "Moody", "yes", "R"))]
    assert _service().find_legislator_in_votes("Moo", votes, "SB 1") is None
    found = _service().find_legislator_in_votes("Moody", votes, "SB 1")
    assert [v["legislator"] for v in found] == ["Moody"]


def test_full_name_still_matches():
    votes = [_vote(VoteRecord("b", "Ashley Moody", "yes", "R"))]
    found = _service().find_legislator_in_votes("Ashley Moody", votes, "SB 1")
    assert [v["vote"] for v in found] == ["yes"]


def _fallback_vote():
    svc = _service()
    svc._fetch_roll_call_vote = AsyncMock(return_value=None)
    actions = [{"text": "Passed Senate", "recordedVotes": [{"chamber": "Senate", "rollNumber": 5, "date": "2026-01-02"}]}]
    return asyncio.run(svc._parse_congress_votes(actions, 119, None, {}))


def test_congress_fallback_has_no_counts():
    (v,) = _fallback_vote()
    assert v.yes_count is None and v.no_count is None and v.other_count is None


def test_no_counts_prints_counts_not_available_never_zero_or_none():
    result = BillInfoResult(
        bill_id="b", bill_identifier="S 1", jurisdiction="US", title="T", description=None, session="119",
        status=None, chamber="senate", sponsors=[], actions=[], votes=_fallback_vote(),
    )
    doc = _service().format_bill_info_document(result)
    assert "Counts: not available" in doc
    assert "yes 0" not in doc and "yes None" not in doc


def test_real_counts_still_print():
    result = BillInfoResult(
        bill_id="b", bill_identifier="S 1", jurisdiction="US", title="T", description=None, session="119",
        status=None, chamber="senate", sponsors=[], actions=[], votes=[_vote()],
    )
    assert "Counts: yes 1, no 1, other 0" in _service().format_bill_info_document(result)
