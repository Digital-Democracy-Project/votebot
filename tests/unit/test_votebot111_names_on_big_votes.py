"""VOTEBOT-111: the pre-fetched bill document names who voted No on a big vote.

HR 185's vote ("On Motion to Suspend the Rules and Pass, as Amended", 419-4-10) matched no key-vote word and has
more than 50 members, so the model was handed party counts and no names. Golden files in `golden/` were captured
by running the OLD formatter (origin/main 6b84fad0, a detached worktree) on the same stand-in votes."""

from pathlib import Path

import pytest

from tests.unit.votebot111_fixtures import cases, make_vote, render

GOLDEN = Path(__file__).parent / "golden"
HR185 = "On Motion to Suspend the Rules and Pass, as Amended"


@pytest.mark.parametrize("motion", [HR185, "Passed", "Motion to Pass the bill", "Suspend the Rules"])
def test_the_four_no_voters_are_named_on_a_433_member_vote(motion):
    text = render(make_vote(motion, 419, 4, 10))
    for i in range(4):
        assert f"no{i:03d}" in text
    assert "no004" not in text


@pytest.mark.parametrize("motion", [HR185, "Motion to Pass the bill", "Suspend the Rules"])
def test_pass_and_suspend_the_rules_are_key_votes_so_the_yes_names_are_listed_too(motion):
    assert "yes000" in render(make_vote(motion, 419, 4, 10))


def test_a_big_vote_whose_motion_is_not_a_key_vote_still_names_the_no_voters_and_the_others_but_not_the_yes():
    text = render(make_vote("Motion to recommit", 419, 4, 10))
    assert all(f"no{i:03d}" in text for i in range(4))
    assert "notvoting000" in text
    assert "yes000" not in text


def test_the_pass_word_is_a_whole_word():
    # "bypass" / "passage of time" are not the word "pass": the Yes names stay hidden on a big vote
    assert "yes000" not in render(make_vote("Bypass committee", 419, 4, 10))
    assert "yes000" in render(make_vote("On Motion to Suspend the Rules and Pass", 419, 4, 10))


def test_the_cap_of_20_per_party_and_the_more_note_hold_for_no_names():
    text = render(make_vote("Motion to recommit", 100, 80, 0))  # 40 No per party
    assert "no039" in text and "no040" not in text and "no000" in text  # 20 per party shown
    assert text.count("(+20 more)") == 2


@pytest.mark.parametrize("name", sorted(p.stem for p in GOLDEN.glob("*.txt")))
def test_votes_the_old_code_already_handled_print_exactly_what_they_printed(name):
    assert cases()[name] == (GOLDEN / f"{name}.txt").read_text()
