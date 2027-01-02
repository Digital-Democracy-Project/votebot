"""VOTEBOT-131: one link per destination, and none back to the page the visitor is on.

The fixture is the shape of a real answer seen on a U.S. House bill page (HR 11346): the source links all
pointed at the bill's own page on our site, spelled differently from the page's own address
(`/bill/US/119/HR%2011346` against `/bill/us/119/hr-11346/<title>`), so the chat showed a link back to
the page the visitor was reading. No model call is made: the answer and the citations are recorded.
"""

from __future__ import annotations

from tests.unit.test_broker_positions_and_links import SITE, _bill_chunk
from tests.unit.test_ocd_bill_id_retrieval import BILL, NEW_INDEX, _service
from votebot.api.schemas.chat import Citation, PageContext
from votebot.core.citations import is_current_page, one_link_per_destination
from votebot.core.prompts import LINK_RULES, build_system_prompt
from votebot.services.vector_store import SearchResult

HR_PAGE = PageContext(
    type="bill", id="HR 11346", jurisdiction="US", session="119", ocd_bill_id=BILL,
    title="D.C. Violent Crime Accountability Act",
    url="https://digitaldemocracyproject.org/bill/us/119/hr-11346/dc-violent-crime-accountability-act",
)
OWN_PAGE = "https://digitaldemocracyproject.org/bill/US/119/HR%2011346"
ARCHIVE = "https://archive.test/us/119/hr11346.pdf"


def _cite(url, source="OpenStates archive", doc=None):
    return Citation(source=source, document_id=doc or url or source, excerpt="", url=url)


class TestCurrentPage:
    def test_the_bill_page_in_either_spelling_is_the_current_page(self):
        assert is_current_page(OWN_PAGE, HR_PAGE)
        assert is_current_page(HR_PAGE.url, HR_PAGE)
        assert is_current_page("https://www.digitaldemocracyproject.org/bill/us/119/hr-11346/", HR_PAGE)
        assert is_current_page("https://dev.digitaldemocracyproject.org/bill/US/119/HR%2011346", HR_PAGE)

    def test_another_host_with_a_bill_shaped_path_is_kept(self):
        assert not is_current_page("https://legislature.example/bill/us/119/hr-11346/", HR_PAGE)
        assert not is_current_page("https://digitaldemocracyproject.org.evil.example/bill/US/119/HR%2011346", HR_PAGE)

    def test_another_bill_session_or_jurisdiction_is_not(self):
        assert not is_current_page("https://digitaldemocracyproject.org/bill/US/119/HR%2011347", HR_PAGE)
        assert not is_current_page("https://digitaldemocracyproject.org/bill/US/118/HR%2011346", HR_PAGE)
        assert not is_current_page("https://digitaldemocracyproject.org/bill/DC/119/HR%2011346", HR_PAGE)

    def test_an_outside_source_is_not(self):
        assert not is_current_page(ARCHIVE, HR_PAGE)

    def test_a_general_page_is_only_its_own_address(self):
        page = PageContext(type="general", url="https://site.test/explore")
        assert is_current_page("https://site.test/explore/", page)
        assert not is_current_page("https://site.test/bill/US/119/HR%2011346", page)
        assert not is_current_page(OWN_PAGE, None)


class TestOneLinkPerDestination:
    def test_the_recorded_answer_cites_nothing_that_goes_back_to_the_page(self):
        # the live answer: a "Digital Democracy Project" and an "OpenStates archive" source, both the bill's own page
        citations = [_cite(OWN_PAGE, "Digital Democracy Project"), _cite(OWN_PAGE, "OpenStates archive", "chunk-2")]
        assert one_link_per_destination(citations, HR_PAGE) == []

    def test_the_same_address_from_two_chunks_is_one_source(self):
        a, b = _cite(ARCHIVE, doc="chunk-1"), _cite(ARCHIVE.upper().replace("HTTPS", "https"), doc="chunk-2")
        assert one_link_per_destination([a, b], HR_PAGE) == [a]

    def test_an_outside_source_and_another_page_are_kept_once_in_order(self):
        other = _cite("https://digitaldemocracyproject.org/bill/US/119/HR%2011347", "Other bill")
        outside = _cite(ARCHIVE)
        assert one_link_per_destination([outside, other, _cite(OWN_PAGE), outside], HR_PAGE) == [outside, other]

    def test_a_citation_with_no_address_is_kept(self):
        plain = _cite(None, "Congress.gov")
        assert one_link_per_destination([plain, _cite(OWN_PAGE)], HR_PAGE) == [plain]


class TestTheCurrentBillKeepsItsOutsideSource:
    """The source header the model is shown carries the bill's own page only for OTHER bills."""

    def _linked(self, page):
        svc = _service(NEW_INDEX)
        svc.settings = svc.settings.model_copy(update={"ddp_site_base_url": SITE})
        (chunk,) = svc._link_to_ddp_pages([_bill_chunk()], page)
        return chunk.metadata["url"]

    def test_on_the_bill_s_own_page_the_source_is_the_outside_address(self):
        assert self._linked(PageContext(type="bill", id="HB 219", ocd_bill_id=BILL)) == "https://flsenate.gov/hb219.pdf"

    def test_on_another_bill_or_a_general_page_it_is_our_page(self):
        assert self._linked(PageContext(type="bill", id="HB 1", ocd_bill_id="someone-else")).startswith(SITE + "/bill/")
        assert self._linked(PageContext(type="general")).startswith(SITE + "/bill/")
        assert self._linked(None).startswith(SITE + "/bill/")


class TestPromptRule:
    """Ramon's rule (VOTEBOT-131, 2027-01-02): the model gives a useful citation link or none. Prompt only: no code
    rewrites the model's text. Tests can show the rule is in every prompt; they cannot show the model obeys it."""

    RULE_PHRASES = (
        "Give a link only when it is a useful citation",
        "Otherwise give no link at all",
        "Never link the page the visitor is on",
        "Never give the same web address twice",
        "A link to an outside source is fine once",
        "When in doubt, leave the link out",
    )

    def test_the_link_rules_are_in_every_system_prompt(self):
        for page in ("bill", "legislator", "organization", "general"):
            for version_aware in (False, True):
                prompt = build_system_prompt(page, version_aware=version_aware)
                assert LINK_RULES in prompt
                assert prompt.count("Links in your answer") == 1  # said once
        for phrase in self.RULE_PHRASES:
            assert phrase in LINK_RULES

    def test_the_rule_comes_after_the_older_linking_instructions(self):
        prompt = build_system_prompt("bill")
        assert prompt.index("## Linking to Bills and Legislators") < prompt.index(LINK_RULES)

    async def _sent_prompts(self, run):
        from tests.unit.test_deterministic_citations import _agent

        agent = _agent("An answer.", [])
        sent = []
        inner_stream, inner_complete = agent.llm.stream, agent.llm.complete

        def stream(**kwargs):
            sent.append(kwargs["system_prompt"])
            return inner_stream(**kwargs)

        async def complete(**kwargs):
            sent.append(kwargs["system_prompt"])
            return await inner_complete(**kwargs)

        agent.llm.stream, agent.llm.complete = stream, complete
        await run(agent, HR_PAGE)
        return sent

    async def test_both_agent_paths_send_the_rule_to_the_model(self):
        from tests.unit.test_deterministic_citations import _non_streamed, _streamed

        for run in (_streamed, _non_streamed):
            sent = await self._sent_prompts(run)
            assert sent and all(LINK_RULES in prompt for prompt in sent)


class TestTheRecordedAnswerThroughBothAgentPaths:
    """The HR 11346 answer end to end (no model call): the model's own source links and the retrieved chunks,
    through `process_message` and `process_message_stream`, come out with no link back to the page."""

    ANSWER = (
        "The bill raises penalties for violent crimes involving firearms by youth offenders. "
        f"[Source: Digital Democracy Project]({OWN_PAGE}) [Source: OpenStates archive]({OWN_PAGE}) "
        f"[Source: OpenStates archive]({ARCHIVE})"
    )

    def _agent(self):
        from tests.unit.test_deterministic_citations import _agent

        chunk = SearchResult(
            id=f"bill-text:{BILL}:1-chunk-0", content="", score=0.5,
            metadata={"source": "OpenStates archive", "url": ARCHIVE, "ocd_bill_id": BILL},  # as retrieval now leaves the current bill
        )
        return _agent(self.ANSWER, [chunk])

    async def test_streaming(self):
        from tests.unit.test_deterministic_citations import _streamed

        citations = await _streamed(self._agent(), HR_PAGE)
        assert [c.url for c in citations] == [ARCHIVE]

    async def test_non_streaming(self):
        from tests.unit.test_deterministic_citations import _non_streamed

        citations = await _non_streamed(self._agent(), HR_PAGE)
        assert [c.url for c in citations] == [ARCHIVE]
