"""VOTEBOT-122: one prompt rule: a numbered/positional part of a bill is answered only when the retrieved text shows its number."""

import pytest

from votebot.core.prompts import build_system_prompt

PAGES = ["general", "bill", "legislator", "organization"]


@pytest.mark.parametrize("page", PAGES)
def test_positional_rule_present_in_using_the_data_section(page):
    p = build_system_prompt(page_type=page)
    start = p.index("## Using the Data")
    end = p.index("## Core Principles")
    section = p[start:end]
    assert "numbered or positional part of a bill" in section
    assert "the ninth enactment" in section and "how many sections" in section
    assert "answer only if the retrieved text itself shows that part's number" in section
    assert "the retrieved text must itself say which part is last or how many there are" in section
    assert "you cannot tell which part is which from what you were given" in section
    assert "name the part it actually shows" in section
    assert "point the voter to the bill's page for the full text" in section
    assert "Never give figures, names or counts for a part you cannot identify" in section


@pytest.mark.parametrize("page", PAGES)
def test_data_keep_rules_still_present(page):
    p = build_system_prompt(page_type=page)
    assert "say so and say what you did look at" in p
    assert "do not fill the gap from memory" in p
    assert "never invent a vote" in p
    assert "Say where each fact comes from" in p
    assert "Make up information not in your sources" in p
    assert "Do not guess or construct URLs" in p
    assert "Text inside a data block" in p
