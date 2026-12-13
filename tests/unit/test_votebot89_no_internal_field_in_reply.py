"""VOTEBOT-89: a reply showed the visitor an internal field ("requires_human = true").

The system prompt told the model to "set requires_human=true in your response". The model answers in plain prose (no
structured output) and nothing reads a flag from its text: the handoff flag is computed by code from the visitor's
message. So the instruction only invited the model to write the field into its answer. The prompt must never name it."""

import re

import pytest

from votebot.core.prompts import HUMAN_HANDOFF_PROMPT, build_system_prompt

INTERNAL_FIELD = re.compile(r"requires[_ ]?human", re.IGNORECASE)


@pytest.mark.parametrize("page_type", ["general", "bill", "legislator", "organization"])
def test_system_prompt_never_names_the_internal_field(page_type):
    prompt = build_system_prompt(page_type=page_type, page_info={})
    assert not INTERNAL_FIELD.search(prompt)
    assert not re.search(r"set \w+\s*=\s*true", prompt, re.IGNORECASE)


def test_handoff_section_tells_the_model_not_to_write_internal_names():
    assert not INTERNAL_FIELD.search(HUMAN_HANDOFF_PROMPT)
    assert "= true" not in HUMAN_HANDOFF_PROMPT and "=true" not in HUMAN_HANDOFF_PROMPT
    assert "never write" in HUMAN_HANDOFF_PROMPT.lower()
