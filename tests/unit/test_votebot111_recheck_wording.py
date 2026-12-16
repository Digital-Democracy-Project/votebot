"""VOTEBOT-111: "recheck" and "re-check" ask the bot to verify, like "double check" already does."""

import pytest

from votebot.core.agent import VoteBotAgent

is_dispute = VoteBotAgent._is_dispute_or_correction


@pytest.mark.parametrize("message", [
    "recheck",
    "Recheck your sources",
    "recheck sources",
    "re-check",
    "Please re-check your sources",
    "can you recheck?",
])
def test_recheck_is_a_request_to_verify(message):
    assert is_dispute(None, message) is True


@pytest.mark.parametrize("message", [
    "who voted no",
    "Which legislators voted against the bill?",
    "How did the vote go?",
    "Is there a check on this bill?",
    "rechecked",  # whole words only, like the neighbouring phrases
])
def test_an_ordinary_message_is_still_not_a_dispute(message):
    assert is_dispute(None, message) is False
