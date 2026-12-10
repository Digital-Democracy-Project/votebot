"""VOTEBOT-76: VoteBot no longer offers https://digitaldemocracyproject.org/vote as a link.

The page will not exist on the new website (Ramon, 2026-11-17), so the base prompt's "get started" link and its "Links to
the Voatz app" line sent visitors to a dead page, and the two RAG documents listed the same URL. The test must not match
other addresses that merely start with "/vote" (a "/votebot" or "/voters" address)."""

import pathlib
import re

import pytest

from votebot.core.prompts import SYSTEM_PROMPT_BASE, build_system_prompt

ROOT = pathlib.Path(__file__).resolve().parents[2]
# The /vote page itself: the path ends there or goes on with "/", "?" or "#", never into more letters or digits.
VOTE_PAGE = re.compile(r"digitaldemocracyproject\.org/vote(?![A-Za-z0-9_-])", re.IGNORECASE)


class TestThePatternIsTheRightOne:
    @pytest.mark.parametrize("text", [
        "https://digitaldemocracyproject.org/vote",
        "https://digitaldemocracyproject.org/vote/",
        "https://digitaldemocracyproject.org/vote?ref=chat",
        "see digitaldemocracyproject.org/vote.",
        "https://DigitalDemocracyProject.org/Vote",
    ])
    def test_it_finds_the_vote_page(self, text):
        assert VOTE_PAGE.search(text)

    @pytest.mark.parametrize("text", [
        "https://digitaldemocracyproject.org/votebot",
        "https://votebot.digitaldemocracyproject.org/votebot/v1/content/resolve",
        "https://digitaldemocracyproject.org/voters",
        "https://digitaldemocracyproject.org/voter-guide",
        "https://digitaldemocracyproject.org/bill/FL/2026/HB%20219",
    ])
    def test_it_does_not_find_other_addresses(self, text):
        assert not VOTE_PAGE.search(text)


class TestThePromptsDoNotLinkTheVotePage:
    @pytest.mark.parametrize("page_type", ["general", "bill", "legislator", "organization"])
    def test_no_prompt_names_the_vote_page(self, page_type):
        for version_aware in (False, True):
            prompt = build_system_prompt(page_type=page_type, page_info={"id": "HB 1", "title": "T"}, version_aware=version_aware)
            assert not VOTE_PAGE.search(prompt)

    def test_the_base_prompt_does_not_either(self):
        assert not VOTE_PAGE.search(SYSTEM_PROMPT_BASE)

    def test_the_friendliness_line_is_kept_and_the_voatz_explanation_too(self):
        assert "Be friendly and engaging." in SYSTEM_PROMPT_BASE
        assert "Voters verify their identity and registration status in the Voatz app" in SYSTEM_PROMPT_BASE

    def test_the_section_that_followed_the_removed_line_is_still_there(self):
        assert SYSTEM_PROMPT_BASE.count("## What You Must NOT Do") == 1
        assert "<<LIVE_STATES>>" in SYSTEM_PROMPT_BASE  # the state-list marker (VOTEBOT-73) is untouched


class TestTheRagDocumentsDoNotEither:
    @pytest.mark.parametrize("name", ["VoteBot Agent Instructions.txt", "website_pages.txt"])
    def test_neither_document_gives_the_vote_page(self, name):
        text = (ROOT / "RAG training docs" / name).read_text(encoding="utf-8")
        assert not VOTE_PAGE.search(text)

    def test_the_ingestion_list_keeps_its_other_pages(self):
        text = (ROOT / "RAG training docs" / "website_pages.txt").read_text(encoding="utf-8")
        for page in ("/about", "/faq", "/tally", "/score"):
            assert f"https://digitaldemocracyproject.org{page}\n" in text


EXPLORE = "https://digitaldemocracyproject.org/explore"


class TestTheDefaultGetStartedLinkIsTheExplorePage:
    """The owner's answer (relayed 2026-12-10): the default "get started" link points to the Explore page."""

    @pytest.mark.parametrize("version_aware", [False, True])
    def test_the_prompt_offers_the_explore_page_once_as_the_get_started_link(self, version_aware):
        prompt = build_system_prompt(page_type="general", page_info={}, version_aware=version_aware)
        assert f"offer the link to get started: {EXPLORE}\n" in prompt
        assert prompt.count(EXPLORE) == 1
        assert not VOTE_PAGE.search(prompt)

    def test_the_instructions_document_gives_the_same_link(self):
        text = (ROOT / "RAG training docs" / "VoteBot Agent Instructions.txt").read_text(encoding="utf-8")
        assert f"offer the link to get started: {EXPLORE}" in text

    def test_the_ingestion_list_names_the_explore_page(self):
        text = (ROOT / "RAG training docs" / "website_pages.txt").read_text(encoding="utf-8")
        assert f"{EXPLORE}\n" in text
