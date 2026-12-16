"""Stand-in votes for VOTEBOT-111 (shape of the real HR 185 vote: 419 yes, 4 no, 10 not voting)."""

from votebot.config import Settings
from votebot.services.bill_votes import BillInfoResult, BillVote, BillVotesService, VoteRecord

PARTIES = ["Democratic", "Republican"]


def make_vote(motion, yes, no, other, vote_id="v1"):
    records = []
    for kind, n in (("yes", yes), ("no", no), ("not voting", other)):
        for i in range(n):
            records.append(VoteRecord(f"id-{kind}-{i}", f"{kind.replace(' ', '')}{i:03d}", kind, PARTIES[i % 2]))
    return BillVote(vote_id, motion, "passed", "2026-01-01", "House", yes, no, other, records)


def render(*votes):
    result = BillInfoResult(
        bill_id="b", bill_identifier="HR 185", jurisdiction="US", title="T", description=None, session="119",
        status=None, chamber="house", sponsors=[], actions=[], votes=list(votes),
    )
    return BillVotesService(Settings(_env_file=None)).format_bill_info_document(result)


def cases():
    return {
        "small_non_key": render(make_vote("Motion to table", 30, 7, 3)),
        "small_no_cap": render(make_vote("Amendment", 5, 45, 0)),
        "key_big": render(make_vote("Passed", 419, 4, 10)),
        "key_third_reading": render(make_vote("Third Reading", 60, 45, 5)),
        "big_non_key_yes_only": render(make_vote("Motion to recommit", 200, 0, 0)),
    }
