"""VOTEBOT-86: VoteBot gives people support@digitaldemocracyproject.org, not info@, when it cannot answer (Ramon,
2026-12-06: "Yes, switch VoteBot too"; follows NEXT-358, the website's own switch)."""

import pathlib

import pytest

from votebot.core.prompts import (
    LIVE_STATES_UNKNOWN,
    SYSTEM_PROMPT_BASE,
    build_system_prompt,
)

SUPPORT = "support@digitaldemocracyproject.org"
OLD = "info@digitaldemocracyproject.org"
ROOT = pathlib.Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("page_type", ["general", "bill", "legislator", "organization"])
def test_every_prompt_names_support_and_never_info(page_type):
    prompt = build_system_prompt(page_type=page_type)
    assert SUPPORT in prompt
    assert OLD not in prompt


def test_the_cannot_answer_line_is_gone_from_the_base_prompt():
    """VOTEBOT-115: Ramon dropped the support-email fallback; the base prompt says what is missing instead."""
    assert "direct users to" not in SYSTEM_PROMPT_BASE
    assert SUPPORT not in SYSTEM_PROMPT_BASE


def test_the_sentence_used_when_the_state_list_is_unknown_names_support():
    assert SUPPORT in LIVE_STATES_UNKNOWN
    assert OLD not in LIVE_STATES_UNKNOWN


def test_the_rag_instructions_name_support():
    text = (ROOT / "RAG training docs" / "VoteBot Agent Instructions.txt").read_text(encoding="utf-8")
    assert SUPPORT in text
    assert OLD not in text


def test_no_source_file_gives_the_old_address():
    offenders = [str(p.relative_to(ROOT)) for p in (ROOT / "src").rglob("*.py") if OLD in p.read_text(encoding="utf-8")]
    assert offenders == []
