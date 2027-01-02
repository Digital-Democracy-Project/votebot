"""Single conversational agent for VoteBot."""

import asyncio
import contextvars
import re
import time
from dataclasses import dataclass, field
from typing import Any, AsyncIterator

import structlog

from votebot.api.schemas.chat import (
    Citation,
    NavigationContext,
    PageContext,
    ResponseMetadata,
)
from votebot.config import Settings, get_settings
from votebot.utils.bill_choice import (
    BillCandidate,
    SessionDecision,
    VoterChoice,
    build_question,
    decide_session,
)
from votebot.core.citations import chunks_used_by, one_link_per_destination
from votebot.core.prompts import build_system_prompt, format_retrieved_chunks
from votebot.core.reply_filter import ReplyFieldFilter, filter_reply
from votebot.core.retrieval import RetrievalResult, RetrievalService
from votebot.services.bill_tool import (
    BILL_TOOL_DATA_RULE,
    NO_BILL_TEXT_LINE,
    BillTool,
)
from votebot.services.bill_versions import current_version
from votebot.services.broker_lookup import (
    BUDGET_SECONDS,
    BrokerLookupService,
    bare_uuid,
    format_bill_analysis,
    format_bill_org_positions,
    format_bill_scorecard,
    format_concept_poll,
    format_legislator_scorecard,
    format_org_bill_positions,
    format_org_details,
    format_sponsored_bills,
)
from votebot.services.bill_votes import BillVotesService
from votebot.services.legislators import (
    NO_MATCH,
    UNAVAILABLE,
    LegislatorLookupService,
    PeopleMatch,
    format_legislators,
)
from votebot.services.llm import BillVotesToolResult, LLMService, WebSearchCitation
from votebot.services.openstates_client import openstates_base_url, openstates_headers
from votebot.services.usage_summary import schedule_record as schedule_usage_record
from votebot.services.web_search import WebSearchService, WebSearchResult
from votebot.services.webflow_lookup import (
    WebflowLookupService,
    format_org_positions_context,
    format_org_bill_positions_context,
    format_bill_verification_context,
    format_legislator_verification_context,
    format_org_verification_context,
)
from votebot.utils.bill_numbers import BILL_REFERENCE_PATTERN, find_bill_reference, has_bill_reference
from votebot.utils.ddp_urls import ddp_bill_url
from votebot.utils.jurisdictions import STATE_NAME_TO_CODE
from votebot.utils.intent import (
    classify_primary_intent,
    classify_sub_intent,
    normalize_retrieval_sources,
)
from votebot.utils.tasks import cancel_and_wait
from votebot.utils.timings import PhaseTimings

logger = structlog.get_logger()

# A saved quick-action answer was good when it was saved; it ran no retrieval now, so the heuristics that score a fresh
# answer (documents retrieved this turn) would call it weak. Used by the agent's log and by the websocket's stream_end.
CACHED_ANSWER_CONFIDENCE = 0.9


def _phrase_in(text: str, phrase: str) -> bool:
    """True when `phrase` is in `text` as whole words, not inside another word ("bull" is not in "bulletin",
    "confirm" not in "confirmed", "is the" not in "this theory"). Letters and digits are word characters, on both
    sides alike; punctuation and quotes are not. `text` is lower-case."""
    return re.search(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])", text) is not None


# A user correcting the bot states something about a PERSON ("she is a senator", "he became governor"). Every phrase
# names the person with a pronoun: a bare "is the", "became" or "was elected" is in ordinary questions ("What is the
# status...", "What became of this bill?", "Who was elected in 2024?") and made them look like corrections (VOTEBOT-29).
# Written out per pronoun, so each phrase is grammatical ("they were elected", never "they was elected").
CORRECTION_PHRASES = (
    # she / he
    *(
        f"{pronoun} {verb}"
        for pronoun in ("she", "he")
        for verb in (
            "is a", "is the", "is now a", "is now the", "is currently a", "is currently the",
            "was elected", "was appointed", "became",
        )
    ),
    "she's a", "she's the", "he's a", "he's the",
    # they
    *(
        f"they {verb}"
        for verb in (
            "are a", "are the", "are now a", "are now the", "are currently a", "are currently the",
            "were elected", "were appointed", "became",
        )
    ),
    "they're a", "they're the",
)


# When the enrichment lookups of the message being processed (broker, legislators) must be done by
# (a `time.monotonic()` value): ONE budget per message, not one per lookup.
_enrichment_deadline: contextvars.ContextVar[float | None] = contextvars.ContextVar("enrichment_deadline", default=None)


def _enrichment_budget_left() -> float:
    """Seconds the next enrichment lookup may take. The services stop themselves at the deadline and
    return what they have; this is the hard stop a second later."""
    deadline = _enrichment_deadline.get()
    return BUDGET_SECONDS + 1.0 if deadline is None else max(0.1, deadline - time.monotonic()) + 1.0


# Words that are not part of a person's name even when capitalised: US states (a "Why Florida?" is not a person).
US_STATES = frozenset(
    "alabama alaska arizona arkansas california colorado connecticut delaware florida georgia hawaii idaho illinois "
    "indiana iowa kansas kentucky louisiana maine maryland massachusetts michigan minnesota mississippi missouri "
    "montana nebraska nevada ohio oklahoma oregon pennsylvania tennessee texas utah vermont virginia wisconsin "
    "wyoming congress senate house".split()
)

# Capitalised words that are titles or question words, never part of a name ("Rep. Smith", "Who Moody")
# An answer that says it does not know (confidence penalty, and no fallback citations: such an answer
# can still repeat words from the chunks it failed to use).
UNCERTAINTY_PHRASES = ("i'm not sure", "i don't know", "i cannot find", "no information", "unclear")

NAME_STOPWORDS = frozenset(
    "who whom whose what which when where why how is are was were did does do can could would should will tell show "
    "explain give list find senator sen rep reps representative representatives congressman congressmen congresswoman "
    "congressperson legislator legislators delegate speaker assemblyman assemblywoman assemblymember lawmaker mr mrs "
    "ms dr hon".split()
)

# A message that opens by asking who someone is: the words after it are taken as a name even when typed in
# lower case ("who is nancy pelosi"), and one word is enough ("Who is Pelosi?") when it names exactly one person.
ASKS_WHO = re.compile(r"\s*(who is|who's|who was|tell me about|what do you know about)\b", re.IGNORECASE)
# Words that end a name after ASKS_WHO ("who is nancy pelosi and which district...").
NAME_BREAKERS = frozenset(
    "and which what where how when why does do is are was were in of from for the a an that who whom with about".split()
)

# A word that says the message is about a legislator, so a name in it is worth looking up.
# A question about the bill's concept poll (VOTEBOT-59): the poll is only fetched when asked about
POLL_QUERY = re.compile(
    r"\b(polls?|polled|surveys?|concept (poll|statements?|votes?)|concept-poll)\b"
    r"|\bwhat (do|are|did) (other |most )?(people|voters|visitors|users|folks|others) (think|thinking|say|saying|vote|voting)\b"
    r"|\bhow (are|do|did) (other |most )?(people|voters|visitors|users|others) (feel|voting|voted|vote|responding)\b",
    re.IGNORECASE,
)

# A question about how votes compare with the voters (VOTEBOT-60): the scorecard is only fetched when asked about.
# Some words say it on their own; "constituents", "district" and "voters" do only next to a word about voting or
# wanting, so "which districts does this bill affect?" or "what services help constituents?" are not scorecard questions.
_ALIGNMENT_ALONE = re.compile(r"\b(accountab\w*|align(?:ed|ment)?|scorecards?)\b|\bin line with\b", re.IGNORECASE)
_ALIGNMENT_SUBJECT = re.compile(r"\b(constituents?|districts?|voters?)\b", re.IGNORECASE)
_ALIGNMENT_ABOUT_VOTING = re.compile(
    r"\b(vote[sd]?|voting|support\w*|oppos\w*|want(?:ed|s)?|prefer\w*|fe(?:el|lt)|match(?:ed|es|ing)?|against|agree\w*|"
    r"disagree\w*)\b",
    re.IGNORECASE,
)


# On a legislator's page a question about their score or how often they vote with their voters is the same question
LEGISLATOR_ALIGNMENT_ALSO = re.compile(r"\bscores?(?:card)?\b|\bhow often\b[^.?!]*\bvot\w*\b[^.?!]*\bwith\b|\bvot(?:e|es|ed|ing) with\b", re.IGNORECASE)


def asks_about_alignment(message: str, also: re.Pattern[str] | None = None) -> bool:
    """True when the message asks how votes compare with the voters (the scorecard's subject)."""
    return bool(
        _ALIGNMENT_ALONE.search(message)
        or (also is not None and also.search(message))
        or (_ALIGNMENT_SUBJECT.search(message) and _ALIGNMENT_ABOUT_VOTING.search(message))
    )


LEGISLATOR_CUES = re.compile(
    r"(?<!\w)(senators?|sen\.|representatives?|reps?\.|congress(?:man|men|woman|women|person|people)|legislators?|"
    r"assembly(?:man|woman|member)s?|delegates?|lawmakers?|speaker)(?!\w)",
    re.IGNORECASE,
)


@dataclass
class _Services:
    """The clients and caching lookups an agent uses. Built once per process and shared (VOTEBOT-37)."""

    llm: LLMService
    retrieval: RetrievalService
    web_search: WebSearchService
    bill_votes: BillVotesService
    broker_lookup: BrokerLookupService
    legislators: LegislatorLookupService


_shared_services: tuple[Settings, _Services] | None = None


def _services_for(settings: Settings) -> _Services:
    """The process-wide services for `settings`.

    The routes build a `VoteBotAgent` for every message; building the services with it meant a new Pinecone, OpenAI and
    httpx client each time, and caches that live on a service (api-v3's bill versions, party lookups) never survived
    to the next message. They are kept while the same settings object is used (always, in production), and rebuilt
    for any other, so a test or a reload with new settings gets its own. Not here: `WebflowLookupService`, whose
    caches never expire (it is the legacy index's, and builds no client).
    """
    global _shared_services
    if _shared_services is None or _shared_services[0] is not settings:
        _shared_services = (
            settings,
            _Services(
                llm=LLMService(settings),
                retrieval=RetrievalService(settings),
                web_search=WebSearchService(settings),
                bill_votes=BillVotesService(settings),
                broker_lookup=BrokerLookupService(settings),
                legislators=LegislatorLookupService(settings),
            ),
        )
    return _shared_services[1]


async def warm_up_services(settings: Settings) -> None:
    """Warm the clients chat uses, so the first message after a deploy or restart is not the slow one (VOTEBOT-49).

    Opens the Pinecone index (read only: it never creates one) and makes one request to it, and makes one tiny
    embedding call, on the shared services (`_services_for`), so what is warm is what chat uses. Meant to run in the
    background at startup: it never raises, and says in the log whether it ran or failed.
    """
    began = time.perf_counter()
    try:
        vector_store = _services_for(settings).retrieval.vector_store
        outcomes = await asyncio.gather(
            vector_store.warm(),
            vector_store.embedding_service.embed("warm up"),  # `embed`, not `embed_query`: no entry in the query cache
            return_exceptions=True,
        )
    except Exception as e:  # noqa: BLE001 -- a warm-up must never stop startup
        logger.warning("Warm-up failed", error=str(e))
        return
    failed = []
    for name, outcome in zip(("pinecone", "embeddings"), outcomes, strict=True):
        if isinstance(outcome, BaseException):
            failed.append(name)
            logger.warning("Warm-up failed", client=name, error=str(outcome))
    index_found = outcomes[0] is True
    logger.info(
        "Warm-up finished" if index_found and not failed else "Warm-up incomplete",
        failed=failed,
        pinecone_index_found=index_found,
        duration_ms=int((time.perf_counter() - began) * 1000),
    )


async def close_services(settings: Settings) -> None:
    """Close what the shared services hold open (the lifespan calls it at shutdown). Does nothing if no message
    was ever served, so shutting down never builds the services just to close them."""
    if _shared_services is not None and _shared_services[0] is settings:
        await _shared_services[1].bill_votes.close()


@dataclass
class AgentResult:
    """Result from the agent's message processing."""

    response: str
    citations: list[Citation]
    confidence: float
    requires_human: bool
    tokens_used: int
    retrieval_count: int
    cached: bool = False
    web_search_used: bool = False
    web_citations: list[WebSearchCitation] | None = None
    response_id: str | None = None  # For stateful conversations
    bill_votes_tool_used: bool = False
    bill_votes_tool_duration_ms: int | None = None
    bill_votes_result: BillVotesToolResult | None = None


ASK_SESSION_LIST_SECONDS = 3.0  # the session list only words the which-session question; past this the codes alone are used
INITIAL_SEARCH_SECONDS = 3.0  # the one search after an unclear reply (VOTEBOT-95, decision 11)
INITIAL_SEARCH_MIN_SCORE = 0.7  # the same bar as the title resolver


@dataclass
class BillResolution:
    """What `_prefetch_bill_info` settled about the session of a typed bill, handed back for the which-session question."""

    ask: SessionDecision | None = None
    state: str = ""
    bill_number: str = ""
    fallback_reasons: list[str] = field(default_factory=list)


@dataclass
class AskTurn:
    """A fixed reply that is the question itself, and the `pending_choice` the websocket stores for the next message."""

    text: str
    pending: dict


@dataclass
class PreModelContext:
    """Everything the streaming answer gathers before the model is called (`_gather_premodel_context`)."""

    retrieval_result: RetrievalResult
    retrieved_context: str
    rag_confidence: float
    bill_info_context: str = ""
    bill_votes_tool_used: bool = False
    bill_votes_tool_duration_ms: int | None = None
    legislator_info_context: str = ""
    vote_verification_context: str = ""
    org_positions_context: str = ""
    org_bill_positions_context: str = ""
    webflow_verification_context: str = ""
    bill_broker_context: str = ""
    legislator_scorecard_context: str = ""
    legislator_sponsored_context: str = ""
    ask: AskTurn | None = None  # set instead of answering: the voter is asked which session first (VOTEBOT-95)


@dataclass
class StreamChunkData:
    """Data for a streaming response chunk."""

    text: str
    done: bool = False
    citations: list[Citation] | None = None
    metadata: ResponseMetadata | None = None
    pending_choice: dict | None = None  # on the final chunk of a which-session question: what to store for the next message


class VoteBotAgent:
    """
    Single conversational agent that handles all VoteBot interactions.

    This agent:
    - Determines intent from message and page context
    - Retrieves relevant information using RAG
    - Generates grounded, neutral responses
    - Extracts citations from retrieved sources
    - Determines if human handoff is needed
    """

    def __init__(self, settings: Settings | None = None):
        """
        Initialize the agent.

        Args:
            settings: Application settings. Uses default if not provided.
        """
        self.settings = settings or get_settings()
        services = _services_for(self.settings)
        self.llm = services.llm
        self.retrieval = services.retrieval
        self.web_search = services.web_search
        self.bill_votes = services.bill_votes
        self.webflow_lookup = WebflowLookupService(self.settings)
        self.broker_lookup = services.broker_lookup
        self.legislators = services.legislators

    def _normalize_button(self, button: str | None) -> str | None:
        """Apply the feature flag and validate the button type.

        Returns None if the feature is disabled or the button type isn't recognized.
        Returns the canonical type string otherwise (one of summary / pros_cons / status_votes).
        """
        if not button:
            return None
        if not getattr(self.settings, "quick_action_buttons_enabled", False):
            return None
        from votebot.services.button_cache import ALL_BUTTON_TYPES
        return button if button in ALL_BUTTON_TYPES else None

    async def _button_cache_scope(self, page_context: PageContext) -> tuple[str, str | None] | None:
        """(cache id, current version's document_id) for this page's bill, or None = do not cache.

        Legacy index: the bill's slug, version None (DDP-Sync's invalidation event clears it).
        Canonical-id index (VOTEBOT-15): the OpenStates bill id, and the id of the bill's CURRENT
        version, which is stored with the entry and compared on every hit. A new version makes the
        stored one stale by itself, so nothing has to publish an invalidation for that index, and
        the existing `ButtonCache` key shape and `DELETE /cache/button/{id}` keep working. When
        api-v3 cannot say which version is current, nothing is cached or served from cache.
        "Current" comes from `BillVersionService`'s 120 s in-process cache, the same lookup
        retrieval uses, so a cached answer is never staler than an uncached one would be.
        """
        if self.settings.bill_filter_key != "ocd_bill_id":
            slug = getattr(page_context, "slug", None)
            return (slug, None) if slug else None
        ocd_bill_id = getattr(page_context, "ocd_bill_id", None)
        if not ocd_bill_id:
            return None
        try:
            current = current_version(await self.retrieval.bill_versions.get_versions(ocd_bill_id))
        except Exception as e:  # noqa: BLE001 -- a version lookup problem must cost the cache, not the answer
            logger.warning("ButtonCache: could not determine the current version", error=str(e))
            return None
        return (ocd_bill_id, current.document_id) if current else None

    async def _maybe_serve_from_button_cache(
        self,
        *,
        page_context: PageContext,
        button: str | None,
    ) -> dict | None:
        """Return cache-hit payload on hit, or None on miss / non-cacheable / no slug.

        Return shape on hit:
            {
                "response": str,
                "citations": list[Citation],
                "cache_hit_metadata": {
                    "grounding_status": str,
                    "retrieval_count": int | None,
                    "retrieval_sources": list[str] | None,
                },
            }

        ``cache_hit_metadata`` is passed through to ``_log_query`` so the
        cache-hit query_processed event preserves the original response's
        grounding_status / retrieval_sources instead of being recomputed
        from ``retrieval_count=0`` (which would force "ungrounded").

        Legacy v1 entries lack the grounding triplet — for those, the
        helper substitutes ``grounding_status="legacy_unknown"`` so the
        eval script can exclude them from grounding-rate denominators.
        """
        if not button:
            return None
        from votebot.services.button_cache import (
            CACHEABLE_TYPES,
            LEGACY_GROUNDING_STATUS,
            get_button_cache,
        )
        if button not in CACHEABLE_TYPES:
            return None
        scope = await self._button_cache_scope(page_context)
        if not scope:
            return None
        slug, version = scope
        cached = await get_button_cache().get(slug, button)
        if not cached:
            return None
        if version and cached.get("document_id") != version:
            logger.info("ButtonCache: stale version, regenerating", slug=slug, button_type=button)
            return None
        # Reconstruct Citation objects from the stored dicts so the streaming
        # caller's citation pipeline doesn't have to know about the cache shape.
        cit_objs = [
            Citation(
                source=c.get("source", ""),
                document_id=c.get("document_id", ""),
                excerpt=c.get("excerpt", ""),
                url=c.get("url", ""),
                relevance_score=c.get("relevance_score", 0.0),
            )
            for c in cached.get("citations", [])
        ]
        logger.info(
            "ButtonCache: hit",
            slug=slug,
            button_type=button,
            cached_at=cached.get("cached_at"),
        )
        return {
            "response": cached.get("response", ""),
            "citations": cit_objs,
            "cache_hit_metadata": {
                # Missing grounding_status indicates a v1 (legacy) entry;
                # mark it so the eval script can exclude from rates.
                "grounding_status": cached.get(
                    "grounding_status", LEGACY_GROUNDING_STATUS
                ),
                "retrieval_count": cached.get("retrieval_count"),
                "retrieval_sources": cached.get("retrieval_sources"),
            },
        }

    @staticmethod
    def _derive_grounding_metadata(
        result: "AgentResult",
        retrieval_result: "RetrievalResult | None",
    ) -> dict:
        """Compute grounding_status, retrieval_count, retrieval_sources for an event.

        Used at cache-write time so the cached payload preserves the
        grounding triplet, and at cache-miss log time. Cache-hit logging
        bypasses this entirely and uses ``cache_hit_metadata`` from the
        cached payload directly.
        """
        retrieval_sources = None
        if retrieval_result and retrieval_result.chunks:
            raw_sources = {
                c.metadata.get("document_type")
                for c in retrieval_result.chunks
                if c.metadata and c.metadata.get("document_type")
            }
            retrieval_sources = normalize_retrieval_sources(raw_sources)

        has_citations = len(result.citations) > 0
        retrieval_count = result.retrieval_count
        if retrieval_count > 0 and has_citations:
            grounding_status = "grounded"
        elif retrieval_count > 0:
            grounding_status = "partial"
        else:
            grounding_status = "ungrounded"

        return {
            "retrieval_count": retrieval_count,
            "retrieval_sources": retrieval_sources,
            "grounding_status": grounding_status,
        }

    async def _populate_button_cache(
        self,
        *,
        page_context: PageContext,
        button: str | None,
        response_text: str,
        citations: list[Citation],
        confidence: float,
        grounding_status: str,
        retrieval_count: int,
        retrieval_sources: list[str] | None,
    ) -> None:
        """Store a freshly-generated response in the button cache (cacheable types only).

        The grounding triplet (``grounding_status`` / ``retrieval_count`` /
        ``retrieval_sources``) is persisted alongside the response so a
        future cache-hit query_processed event can faithfully reproduce
        the original grounding metadata. See plan §1.1.
        """
        if not button:
            return
        from votebot.services.button_cache import CACHEABLE_TYPES, get_button_cache
        if button not in CACHEABLE_TYPES:
            return
        scope = await self._button_cache_scope(page_context)
        if not scope:
            return
        slug, version = scope
        await get_button_cache().set(
            slug,
            button,
            {
                **({"document_id": version} if version else {}),
                "response": response_text,
                "citations": [
                    {
                        "source": c.source,
                        "document_id": c.document_id,
                        "excerpt": c.excerpt,
                        "url": c.url,
                        "relevance_score": c.relevance_score,
                    }
                    for c in citations
                ],
                "confidence": confidence,
                "grounding_status": grounding_status,
                "retrieval_count": retrieval_count,
                "retrieval_sources": retrieval_sources,
            },
        )

    def _log_query(
        self,
        *,
        session_id: str,
        message: str,
        result: AgentResult,
        page_context: PageContext,
        channel: str,
        start_time: float,
        human_active: bool = False,
        client_ip: str | None = None,
        user_agent: str | None = None,
        # Analytics fields
        visitor_id: str | None = None,
        conversation_id: str | None = None,
        session_message_index: int | None = None,
        conversation_message_index: int | None = None,
        entry_referrer: str | None = None,
        page_url: str | None = None,
        scroll_depth: float | None = None,
        time_on_page: int | None = None,
        retrieval_result: "RetrievalResult | None" = None,
        error: bool = False,
        error_type: str | None = None,
        button_type: str | None = None,
        cache_hit: bool | None = None,
        cache_hit_metadata: dict | None = None,
        timings: PhaseTimings | None = None,
        token_usage: Any = None,
        token_usage_expected: bool = False,
    ) -> None:
        """Fire-and-forget log of a completed query to JSONL.

        Wrapped in try/except so logging failures (including missing
        aiofiles dependency) never affect user-facing responses.
        """
        # The usage counters (VOTEBOT-125): a no-op unless the feature is on. `token_usage` is the streamed answer's
        # usage (VOTEBOT-119's tally); `token_usage_expected` says a model call was streamed, so no usage = unavailable.
        try:
            reported = bool(token_usage is not None and token_usage.reported)
            schedule_usage_record(
                visitor_id=visitor_id,
                error=error,
                error_type=error_type,
                first_token_ms=timings.get_mark("first_token") if timings else None,
                tokens_in=token_usage.input_tokens if reported else 0,
                tokens_out=token_usage.output_tokens if reported else 0,
                tokens_unavailable=token_usage_expected and not reported,
                tokens_unsplit=0 if token_usage_expected else max(0, int(result.tokens_used or 0)),
            )
        except Exception:
            logger.warning("Usage counting failed", exc_info=True)
        try:
            from votebot.services.query_logger import get_query_logger

            query_logger = get_query_logger()
            if query_logger is None:
                return

            duration_ms = int((time.perf_counter() - start_time) * 1000)

            citations_dicts = [
                {
                    "source": c.source,
                    "document_id": c.document_id,
                    "url": c.url,
                    "relevance_score": c.relevance_score,
                }
                for c in result.citations
            ]

            page_context_dict = {
                "type": page_context.type,
                "id": page_context.id,
                "title": page_context.title,
                "jurisdiction": page_context.jurisdiction,
                "webflow_id": getattr(page_context, "webflow_id", None),
                "ocd_bill_id": getattr(page_context, "ocd_bill_id", None),
                "slug": getattr(page_context, "slug", None),
            }

            # Intent classification
            primary_intent = classify_primary_intent(page_context.type, message)
            sub_intent = classify_sub_intent(primary_intent, message)

            # has_citations / citations_count are always derived from
            # ``result.citations`` — the cache-hit path replays the same
            # citations list, so this is correct in both branches.
            has_citations = len(result.citations) > 0
            citations_count = len(result.citations)

            # Grounding metadata: cache-hit path preserves the original
            # response's triplet (passed in via ``cache_hit_metadata``);
            # cache-miss path derives fresh from result + retrieval_result.
            # Without this branch, cache hits would always log
            # grounding_status="ungrounded" because retrieval_count=0 on
            # the replay path. Plan §1.3 (B1+B2 fix).
            #
            # Important: do NOT coerce retrieval_count None→0 here. Legacy
            # v1 cache hits store no retrieval_count, and the eval script
            # uses ``None`` to mean "unknown" (excluded from retrieval-miss
            # rate) vs ``0`` which means "deliberately no retrieval ran"
            # (counted as a miss). PM v5 build review caught this drift.
            if cache_hit_metadata is not None:
                retrieval_count = cache_hit_metadata.get("retrieval_count")
                retrieval_sources = cache_hit_metadata.get("retrieval_sources")
                grounding_status = (
                    cache_hit_metadata.get("grounding_status") or "ungrounded"
                )
            else:
                _grounding = self._derive_grounding_metadata(result, retrieval_result)
                retrieval_count = _grounding["retrieval_count"]
                retrieval_sources = _grounding["retrieval_sources"]
                grounding_status = _grounding["grounding_status"]

            external_augmentation = "web" if result.web_search_used else "none"

            # Fallback detection
            fallback_used = False
            fallback_reason = None
            if result.web_search_used:
                if retrieval_count == 0:
                    fallback_used = True
                    fallback_reason = "no_internal_retrieval"
                elif result.confidence < 0.5:
                    fallback_used = True
                    fallback_reason = "low_confidence"

            asyncio.create_task(
                query_logger.log_event(
                    event_type="query_processed",
                    session_id=session_id,
                    visitor_id=visitor_id,
                    conversation_id=conversation_id,
                    session_message_index=session_message_index,
                    conversation_message_index=conversation_message_index,
                    message=message,
                    response=result.response,
                    primary_intent=primary_intent,
                    sub_intent=sub_intent,
                    confidence=result.confidence,
                    retrieval_count=retrieval_count,
                    retrieval_sources=retrieval_sources,
                    has_citations=has_citations,
                    citations_count=citations_count,
                    grounding_status=grounding_status,
                    external_augmentation=external_augmentation,
                    web_search_used=result.web_search_used,
                    fallback_used=fallback_used,
                    fallback_reason=fallback_reason,
                    bill_votes_tool_used=result.bill_votes_tool_used,
                    bill_votes_tool_duration_ms=result.bill_votes_tool_duration_ms,
                    button_type=button_type,
                    cache_hit=cache_hit,
                    handoff_triggered=result.requires_human,
                    error=error,
                    error_type=error_type,
                    page_context=page_context_dict,
                    entry_referrer=entry_referrer,
                    page_url=page_url,
                    scroll_depth=scroll_depth,
                    time_on_page=time_on_page,
                    channel=channel,
                    duration_ms=duration_ms,
                    first_token_ms=timings.get_mark("first_token") if timings else None,
                    phase_ms=timings.phases_ms if timings else None,
                    marks_ms=timings.marks_ms if timings else None,
                    citations=citations_dicts,
                    human_active=human_active,
                    client_ip=client_ip,
                    user_agent=user_agent,
                )
            )
        except Exception:
            logger.warning("Query logging failed", exc_info=True)

    async def process_message(
        self,
        message: str,
        session_id: str,
        page_context: PageContext,
        navigation_context: NavigationContext | None = None,
        conversation_history: list[dict] | None = None,
        channel: str = "rest",
        human_active: bool = False,
        client_ip: str | None = None,
        user_agent: str | None = None,
        button: str | None = None,
        # Analytics fields
        visitor_id: str | None = None,
        conversation_id: str | None = None,
        session_message_index: int | None = None,
        conversation_message_index: int | None = None,
        entry_referrer: str | None = None,
        page_url: str | None = None,
        scroll_depth: float | None = None,
        time_on_page: int | None = None,
    ) -> AgentResult:
        """
        Process a user message and generate a response.

        Args:
            message: The user's message
            session_id: Session identifier
            page_context: Context about the current page
            navigation_context: Optional navigation context
            conversation_history: Optional previous messages
            channel: Source channel ("rest" or "websocket")
            human_active: Whether a human agent is active (for logging)

        Returns:
            AgentResult with the response and metadata
        """
        _start_time = time.perf_counter()
        _enrichment_deadline.set(time.monotonic() + BUDGET_SECONDS)  # one budget for this message's lookups

        # Normalize button — feature flag off OR unknown type means "no button"
        effective_button = self._normalize_button(button)

        logger.info(
            "Processing message",
            session_id=session_id,
            page_type=page_context.type,
            message_preview=message[:100],
            button=effective_button,
        )

        # Step 0: Try button cache for cacheable button types
        cache_hit_result = await self._maybe_serve_from_button_cache(
            page_context=page_context,
            button=effective_button,
        )
        if cache_hit_result is not None:
            cached_response = cache_hit_result["response"]
            cached_citations = cache_hit_result["citations"]
            cache_hit_metadata = cache_hit_result["cache_hit_metadata"]
            cached_result = AgentResult(
                response=cached_response,
                citations=cached_citations,
                confidence=CACHED_ANSWER_CONFIDENCE,
                requires_human=False,
                tokens_used=0,
                retrieval_count=0,
                cached=True,
            )
            self._log_query(
                session_id=session_id,
                message=message,
                result=cached_result,
                page_context=page_context,
                channel=channel,
                start_time=_start_time,
                human_active=human_active,
                client_ip=client_ip,
                user_agent=user_agent,
                visitor_id=visitor_id,
                conversation_id=conversation_id,
                session_message_index=session_message_index,
                conversation_message_index=conversation_message_index,
                entry_referrer=entry_referrer,
                page_url=page_url,
                scroll_depth=scroll_depth,
                time_on_page=time_on_page,
                retrieval_result=None,
                button_type=effective_button,
                cache_hit=True,
                cache_hit_metadata=cache_hit_metadata,
            )
            return cached_result

        # Step 1: Retrieve relevant context
        retrieval_result = await self.retrieval.retrieve(
            query=message,
            page_context=page_context,
        )

        # Step 2: Format retrieved context
        retrieved_context = format_retrieved_chunks(
            [
                {
                    "id": chunk.id,
                    "content": chunk.content,
                    "metadata": chunk.metadata,
                }
                for chunk in retrieval_result.chunks
            ],
            current_document_id=retrieval_result.current_document_id,
        )
        if retrieval_result.notes:
            retrieved_context = "\n\n".join([*retrieval_result.notes, retrieved_context])

        # Step 3: If user is disputing/verifying vote info, fetch directly from OpenStates
        vote_verification_context = ""
        is_dispute = self._is_dispute_or_correction(message)
        logger.info(
            "Checking dispute/verification trigger (non-streaming)",
            message=message[:50],
            is_dispute=is_dispute,
            page_type=page_context.type if page_context else None,
        )
        if is_dispute:
            logger.info("Dispute detected, attempting vote verification (non-streaming)")
            vote_verification_context = await self._verify_legislator_vote(
                message=message,
                page_context=page_context,
                conversation_history=conversation_history,
            )
            if vote_verification_context:
                logger.info(
                    "Vote verification successful (non-streaming)",
                    context_length=len(vote_verification_context),
                )
            else:
                logger.warning(
                    "Vote verification returned empty (non-streaming)",
                    message=message[:50],
                )

        # Step 3b: Pre-fetch org positions from Webflow CMS
        org_positions_context = ""
        if (page_context and page_context.type == "bill"
                and self._is_org_position_query(message)):
            org_positions_context = await self._prefetch_bill_org_positions(page_context)

        # Step 3c: Pre-fetch bill positions from Webflow CMS for org pages
        org_bill_positions_context = ""
        if (page_context and page_context.type == "organization"
                and self._is_bill_position_query(message)):
            org_bill_positions_context = await self._prefetch_org_bill_positions(page_context)

        # Step 3d: Webflow CMS verification for all page types on disputes
        webflow_verification_context = ""
        if is_dispute and page_context and page_context.type in ("bill", "legislator", "organization"):
            webflow_verification_context = await self._verify_from_webflow(page_context)

        # Step 3e: DDP's LegBot analysis (and, when asked about, the concept poll) of the page's bill
        bill_broker_context = ""
        if self._wants_bill_broker_data(page_context):
            bill_broker_context = await self._prefetch_bill_broker_data(message, page_context)

        # Step 3f: DDP's constituent-alignment scorecard of the page's legislator
        legislator_scorecard_context = ""
        if self._wants_legislator_scorecard(page_context):
            legislator_scorecard_context = await self._prefetch_legislator_scorecard(message, page_context)

        # Step 3g: the bills the page's legislator sponsors, always given on their page (VOTEBOT-103, plan R3: the page's own entity)
        legislator_sponsored_context = ""
        if self._wants_legislator_scorecard(page_context):
            legislator_sponsored_context = await self._prefetch_legislator_sponsored(page_context)

        # Step 4: Build page info for prompt
        page_info = self._extract_page_info(page_context)

        # Step 5: Build system prompt with verification context if available
        # Context order (most authoritative first):
        # 1. webflow_verification_context (CMS facts)
        # 2. org_bill_positions_context
        # 3. org_positions_context
        # 4. vote_verification_context (OpenStates votes)
        # 5. retrieved_context (RAG results)
        full_context = retrieved_context
        if bill_broker_context:
            full_context = f"{full_context}\n\n{bill_broker_context}"  # analysis, after the sources of record
        if legislator_scorecard_context:
            full_context = f"{full_context}\n\n{legislator_scorecard_context}"  # scorecard, likewise
        if legislator_sponsored_context:
            full_context = f"{full_context}\n\n{legislator_sponsored_context}"  # sponsored bills, likewise
        if self.settings.bill_filter_key == "ocd_bill_id":
            # Legislators are not in the canonical-id index: their facts come live from api-v3
            legislator_info_context = await self._legislator_context_from_api_v3(message, page_context)
            if legislator_info_context:
                full_context = f"{legislator_info_context}\n\n{full_context}"
        if vote_verification_context:
            # Put verification context first - it's the authoritative source
            full_context = f"{vote_verification_context}\n\n{full_context}"
        if org_positions_context:
            # Org positions from CMS are authoritative — prepend before RAG
            full_context = f"{org_positions_context}\n\n{full_context}"
        if org_bill_positions_context:
            # Org bill positions from CMS are authoritative — prepend before RAG
            full_context = f"{org_bill_positions_context}\n\n{full_context}"
        if webflow_verification_context:
            # Webflow CMS data is authoritative — prepend before everything
            full_context = f"{webflow_verification_context}\n\n{full_context}"

        system_prompt = build_system_prompt(
            page_type=page_context.type,
            page_info=page_info,
            include_rag_context=True,
            retrieved_context=full_context,
            version_aware=self.settings.bill_filter_key == "ocd_bill_id",
            live_states=await self._live_states(),
        )

        # Step 7: Build messages
        messages = self._build_messages(message, conversation_history)

        # Step 8: Calculate pre-LLM confidence based on retrieval quality
        rag_confidence = self._calculate_rag_confidence(retrieval_result)

        # Step 9: Determine if web search should be enabled
        enable_web_search = self._should_use_web_search(rag_confidence, page_context.type, message)

        # Step 9b: Determine if bill info tool should be enabled
        enable_bill_votes = self._should_use_bill_votes_tool(message, page_context, conversation_history)

        # Step 9c: Enable web search as fallback when bill info tool is enabled
        # This allows hybrid lookup: OpenStates first, then web search if not found
        if enable_bill_votes and not enable_web_search:
            enable_web_search = True
            logger.info("Enabling web search as fallback for bill info tool")

        # Step 10: Generate response (with tools if enabled)
        llm_response = await self.llm.complete(
            messages=messages,
            system_prompt=system_prompt,
            enable_web_search=enable_web_search,
            enable_bill_votes=enable_bill_votes,
            bill_votes_service=self.bill_votes if enable_bill_votes else None,
            page_url_for=lambda result: self._own_page_url(page_context, result),
        )

        # Step 10b: If OpenAI web search was enabled but didn't return citations,
        # fall back to Tavily for supplementary search
        if enable_web_search and not llm_response.web_citations:
            logger.info("OpenAI web search returned no citations, trying Tavily fallback")
            tavily_results = await self._perform_web_search(
                query=message,
                page_context=page_context,
            )
            if tavily_results:
                # Add Tavily results to context and regenerate
                web_context = self.web_search.format_results_for_context(tavily_results)
                enhanced_prompt = f"{system_prompt}\n\n{web_context}"
                llm_response = await self.llm.complete(
                    messages=messages,
                    system_prompt=enhanced_prompt,
                )
                llm_response.web_search_used = True
                llm_response.web_citations = [
                    WebSearchCitation(
                        url=r.url,
                        title=r.title,
                        snippet=r.snippet,
                    )
                    for r in tavily_results
                ]
                logger.info(
                    "Tavily fallback web search added to context",
                    results_count=len(tavily_results),
                )

        # Drop a line that is only an internal field assignment from the reply (VOTEBOT-90)
        llm_response.content = filter_reply(llm_response.content)

        # Step 11: Extract citations from RAG
        citations = self._extract_citations(
            response=llm_response.content,
            retrieved_chunks=retrieval_result.chunks,
        )
        citations = self._cite_chunks_used(llm_response.content, citations, retrieval_result, page_context)
        citations = one_link_per_destination(citations, page_context)  # VOTEBOT-131

        # Step 12: Calculate final confidence
        confidence = self._calculate_confidence(
            response=llm_response.content,
            retrieval_count=retrieval_result.total_retrieved,
            citations=citations,
            web_search_used=llm_response.web_search_used,
            retrieval_result=retrieval_result,
        )

        # Step 13: Check for human handoff
        requires_human = self._check_human_handoff(
            message=message,
            response=llm_response.content,
            confidence=confidence,
        )

        logger.info(
            "Message processed",
            session_id=session_id,
            tokens_used=llm_response.tokens_used,
            confidence=confidence,
            requires_human=requires_human,
            web_search_used=llm_response.web_search_used,
            bill_votes_tool_used=llm_response.bill_votes_tool_used,
        )

        result = AgentResult(
            response=llm_response.content,
            citations=citations,
            confidence=confidence,
            requires_human=requires_human,
            tokens_used=llm_response.tokens_used,
            retrieval_count=retrieval_result.total_retrieved,
            cached=False,
            web_search_used=llm_response.web_search_used,
            web_citations=llm_response.web_citations if llm_response.web_search_used else None,
            response_id=llm_response.response_id,
            bill_votes_tool_used=llm_response.bill_votes_tool_used,
            bill_votes_result=llm_response.bill_votes_result,
        )

        # Populate the button cache for cacheable types (miss path).
        # Compute grounding metadata once and persist it alongside the
        # response so future cache hits can replay it (plan §1.1).
        if effective_button:
            _grounding = self._derive_grounding_metadata(result, retrieval_result)
            await self._populate_button_cache(
                page_context=page_context,
                button=effective_button,
                response_text=result.response,
                citations=result.citations,
                confidence=result.confidence,
                grounding_status=_grounding["grounding_status"],
                retrieval_count=_grounding["retrieval_count"],
                retrieval_sources=_grounding["retrieval_sources"],
            )

        # Fire-and-forget query logging
        self._log_query(
            session_id=session_id,
            message=message,
            result=result,
            page_context=page_context,
            channel=channel,
            start_time=_start_time,
            human_active=human_active,
            client_ip=client_ip,
            user_agent=user_agent,
            visitor_id=visitor_id,
            conversation_id=conversation_id,
            session_message_index=session_message_index,
            conversation_message_index=conversation_message_index,
            entry_referrer=entry_referrer,
            page_url=page_url,
            scroll_depth=scroll_depth,
            time_on_page=time_on_page,
            retrieval_result=retrieval_result,
            button_type=effective_button,
            cache_hit=False if effective_button else None,
        )

        return result

    async def process_message_stream(
        self,
        message: str,
        session_id: str,
        page_context: PageContext,
        navigation_context: NavigationContext | None = None,
        conversation_history: list[dict] | None = None,
        channel: str = "websocket",
        client_ip: str | None = None,
        user_agent: str | None = None,
        human_active: bool = False,
        button: str | None = None,
        # Analytics fields
        visitor_id: str | None = None,
        conversation_id: str | None = None,
        session_message_index: int | None = None,
        conversation_message_index: int | None = None,
        entry_referrer: str | None = None,
        page_url: str | None = None,
        scroll_depth: float | None = None,
        time_on_page: int | None = None,
        voter_choice: VoterChoice | None = None,
    ) -> AsyncIterator[StreamChunkData]:
        """
        Process a message and stream the response.

        Args:
            message: The user's message
            session_id: Session identifier
            page_context: Context about the current page
            navigation_context: Optional navigation context
            conversation_history: Optional previous messages
            channel: Source channel ("rest" or "websocket")
            human_active: Whether a human agent is active (for logging)

        Yields:
            StreamChunkData objects with text fragments
        """
        _start_time = time.perf_counter()
        timings = PhaseTimings(_start_time)
        _enrichment_deadline.set(time.monotonic() + BUDGET_SECONDS)  # one budget for this message's lookups

        # Normalize button — feature flag off OR unknown type means "no button"
        effective_button = self._normalize_button(button)

        logger.info(
            "Processing message (streaming)",
            session_id=session_id,
            page_type=page_context.type,
            button=effective_button,
        )

        # Step 0: Try button cache for cacheable button types (summary / pros_cons).
        # status_votes and free-typed messages skip this and run the full pipeline.
        with timings.phase("button_cache"):
            cache_hit_result = await self._maybe_serve_from_button_cache(
                page_context=page_context,
                button=effective_button,
            )
        if cache_hit_result is not None:
            cached_response = cache_hit_result["response"]
            cached_citations = cache_hit_result["citations"]
            cache_hit_metadata = cache_hit_result["cache_hit_metadata"]
            # Cache-hit needs to mimic the normal streaming pattern, otherwise the
            # widget never displays the response: the WebSocket handler only emits
            # `stream_chunk` for chunks where done=False, and the widget's
            # `finalizeStreamingMessage` early-returns when no streaming-message
            # was created. Yield the text first (done=False), then the done marker.
            timings.mark("first_token")
            yield StreamChunkData(text=cached_response, done=False)
            yield StreamChunkData(
                text="",
                done=True,
                citations=cached_citations,
                metadata=ResponseMetadata(
                    model="cached",
                    tokens_used=0,
                    retrieval_count=0,
                    latency_ms=int((time.perf_counter() - _start_time) * 1000),
                    cached=True,
                ),
            )
            # Log the cache hit so analytics can measure hit rate + latency
            stream_result = AgentResult(
                response=cached_response,
                citations=cached_citations,
                confidence=CACHED_ANSWER_CONFIDENCE,
                requires_human=False,
                tokens_used=0,
                retrieval_count=0,
                cached=True,
            )
            self._log_query(
                session_id=session_id,
                message=message,
                result=stream_result,
                page_context=page_context,
                channel=channel,
                start_time=_start_time,
                human_active=human_active,
                client_ip=client_ip,
                user_agent=user_agent,
                visitor_id=visitor_id,
                conversation_id=conversation_id,
                session_message_index=session_message_index,
                conversation_message_index=conversation_message_index,
                entry_referrer=entry_referrer,
                page_url=page_url,
                scroll_depth=scroll_depth,
                time_on_page=time_on_page,
                retrieval_result=None,
                button_type=effective_button,
                cache_hit=True,
                cache_hit_metadata=cache_hit_metadata,
                timings=timings,
            )
            return

        # Steps 1 to 2h: retrieval and every lookup that does not read its result, started together (VOTEBOT-47)
        pre = await self._gather_premodel_context(
            message, page_context, conversation_history, timings, voter_choice=voter_choice
        )
        retrieval_result = pre.retrieval_result
        if pre.ask is not None:
            # Two sessions have this bill number and the page names none: the reply IS the question (fixed text, no model)
            timings.mark("first_token")
            yield StreamChunkData(text=pre.ask.text, done=False)
            yield StreamChunkData(
                text="",
                done=True,
                citations=[],
                metadata=ResponseMetadata(
                    model="fixed",
                    tokens_used=0,
                    retrieval_count=0,
                    latency_ms=int((time.perf_counter() - _start_time) * 1000),
                ),
                pending_choice=pre.ask.pending,
            )
            self._log_query(
                session_id=session_id,
                message=message,
                result=AgentResult(
                    response=pre.ask.text, citations=[], confidence=CACHED_ANSWER_CONFIDENCE, requires_human=False,
                    tokens_used=0, retrieval_count=0,
                ),
                page_context=page_context,
                channel=channel,
                start_time=_start_time,
                human_active=human_active,
                client_ip=client_ip,
                user_agent=user_agent,
                visitor_id=visitor_id,
                conversation_id=conversation_id,
                session_message_index=session_message_index,
                conversation_message_index=conversation_message_index,
                entry_referrer=entry_referrer,
                page_url=page_url,
                scroll_depth=scroll_depth,
                time_on_page=time_on_page,
                retrieval_result=None,
                button_type=effective_button,
                timings=timings,
            )
            return
        retrieved_context = pre.retrieved_context
        rag_confidence = pre.rag_confidence
        bill_info_context = pre.bill_info_context
        bill_votes_tool_used_in_stream = pre.bill_votes_tool_used
        bill_votes_tool_duration_ms = pre.bill_votes_tool_duration_ms
        legislator_info_context = pre.legislator_info_context
        vote_verification_context = pre.vote_verification_context
        org_positions_context = pre.org_positions_context
        org_bill_positions_context = pre.org_bill_positions_context
        webflow_verification_context = pre.webflow_verification_context
        bill_broker_context = pre.bill_broker_context
        legislator_scorecard_context = pre.legislator_scorecard_context
        legislator_sponsored_context = pre.legislator_sponsored_context

        # Step 3: Build page info and system prompt
        page_info = self._extract_page_info(page_context)

        # Combine RAG context with bill info, legislator info, and verification
        # Context order (most authoritative first):
        # 1. webflow_verification_context (CMS facts)
        # 2. org_bill_positions_context
        # 3. org_positions_context
        # 4. vote_verification_context (OpenStates votes)
        # 5. legislator_info_context / bill_info_context
        # 6. retrieved_context (RAG results)
        full_context = retrieved_context
        chosen_note = ""
        if voter_choice is not None and voter_choice.fresh:  # also when the live lookup came back empty
            chosen_note = f"The voter chose the {voter_choice.candidate.session_code} session of {voter_choice.candidate.gov_id}."
        # VOTEBOT-120: no text of the bill's own document came back: say so, next to the record
        bill_tail = bill_info_context
        if retrieval_result.bill_text_chunks == 0:
            bill_tail = f"{bill_info_context}\n\n{NO_BILL_TEXT_LINE}" if bill_info_context else NO_BILL_TEXT_LINE
        if bill_tail:
            full_context = f"{retrieved_context}\n\n{chosen_note}\n\n{bill_tail}" if chosen_note else f"{retrieved_context}\n\n{bill_tail}"
        elif chosen_note:
            full_context = f"{retrieved_context}\n\n{chosen_note}"
        if legislator_info_context:
            full_context = f"{full_context}\n\n{legislator_info_context}"
        if bill_broker_context:
            full_context = f"{full_context}\n\n{bill_broker_context}"  # analysis, after the sources of record
        if legislator_scorecard_context:
            full_context = f"{full_context}\n\n{legislator_scorecard_context}"  # scorecard, likewise
        if legislator_sponsored_context:
            full_context = f"{full_context}\n\n{legislator_sponsored_context}"  # sponsored bills, likewise
        if vote_verification_context:
            # Put verification context first - it's the authoritative source
            full_context = f"{vote_verification_context}\n\n{full_context}"
        if org_positions_context:
            # Org positions from CMS are authoritative — prepend before everything
            full_context = f"{org_positions_context}\n\n{full_context}"
        if org_bill_positions_context:
            # Org bill positions from CMS are authoritative — prepend before everything
            full_context = f"{org_bill_positions_context}\n\n{full_context}"
        if webflow_verification_context:
            # Webflow CMS data is authoritative — prepend before everything
            full_context = f"{webflow_verification_context}\n\n{full_context}"

        system_prompt = build_system_prompt(
            page_type=page_context.type,
            page_info=page_info,
            include_rag_context=True,
            retrieved_context=full_context,
            version_aware=self.settings.bill_filter_key == "ocd_bill_id",
            live_states=await self._live_states(),
        )

        # Step 4: Determine if web search should be enabled (a fetched bill record answers before low retrieval scores)
        enable_web_search = self._should_use_web_search(
            rag_confidence, page_context.type, message, record_fetched=bool(bill_info_context)
        )

        # Step 5: Build messages
        messages = self._build_messages(message, conversation_history)

        # Step 6: Stream response (with OpenAI web search if enabled)
        full_response = ""
        reply_filter = ReplyFieldFilter()  # holds back only a line that starts like an internal field (VOTEBOT-90)
        web_search_used_in_stream = False
        timings.mark("model_call_start")  # everything before this is the wait before the model is even asked
        # The one get_bill tool (VOTEBOT-93): only with the switch on. Off, the call below is exactly what it was: same
        # arguments, same prompt. The pre-fetched context above stays either way; the tool is an addition to it.
        tool_kwargs: dict = {}
        if self.settings.streaming_bill_tool_enabled:
            system_prompt = f"{system_prompt}\n\n{BILL_TOOL_DATA_RULE}"
            tool_kwargs["bill_tool"] = BillTool(
                self.bill_votes,
                page_context,
                page_url_for=lambda result: self._own_page_url(page_context, result),
                bill_candidates=retrieval_result.bill_candidates,
                voter_choice=voter_choice,
            )
        async for chunk in self.llm.stream(
            messages=messages,
            system_prompt=system_prompt,
            enable_web_search=enable_web_search,
            **tool_kwargs,
        ):
            visible = reply_filter.feed(chunk.text)
            if chunk.done:
                visible += reply_filter.flush()
            full_response += visible
            if visible:
                timings.mark("first_token")  # the first text as the agent hands it on; the socket send follows at once
            if chunk.web_search_used:
                web_search_used_in_stream = True

            if chunk.done:
                if visible:
                    yield StreamChunkData(text=visible, done=False)
                # Extract citations from full response
                citations = self._extract_citations(
                    response=full_response,
                    retrieved_chunks=retrieval_result.chunks,
                )
                citations = self._cite_chunks_used(full_response, citations, retrieval_result, page_context)
                citations = one_link_per_destination(citations, page_context)  # VOTEBOT-131

                confidence = self._calculate_confidence(
                    response=full_response,
                    retrieval_count=retrieval_result.total_retrieved,
                    citations=citations,
                    retrieval_result=retrieval_result,
                )

                yield StreamChunkData(
                    text=chunk.text,
                    done=True,
                    citations=citations,
                    metadata=ResponseMetadata(
                        model=self.settings.openai_model,
                        tokens_used=0,  # Not available in streaming
                        retrieval_count=retrieval_result.total_retrieved,
                        latency_ms=0,  # Calculated by caller
                        cached=False,
                        bill_votes_tool_used=bill_votes_tool_used_in_stream,
                    ),
                )

                # Populate the button cache for cacheable types — only on miss path
                # (cache hit path returned early at the top of this method).
                # Compute grounding metadata once here so the cached payload
                # carries the triplet for future hit replays (plan §1.1).
                if effective_button:
                    _stream_result_for_grounding = AgentResult(
                        response=full_response,
                        citations=citations,
                        confidence=confidence,
                        requires_human=False,
                        tokens_used=0,
                        retrieval_count=retrieval_result.total_retrieved,
                    )
                    _grounding = self._derive_grounding_metadata(
                        _stream_result_for_grounding, retrieval_result
                    )
                    await self._populate_button_cache(
                        page_context=page_context,
                        button=effective_button,
                        response_text=full_response,
                        citations=citations,
                        confidence=confidence,
                        grounding_status=_grounding["grounding_status"],
                        retrieval_count=_grounding["retrieval_count"],
                        retrieval_sources=_grounding["retrieval_sources"],
                    )

                # Log the completed streaming interaction
                stream_result = AgentResult(
                    response=full_response,
                    citations=citations,
                    confidence=confidence,
                    requires_human=False,
                    tokens_used=0,
                    retrieval_count=retrieval_result.total_retrieved,
                    bill_votes_tool_used=bill_votes_tool_used_in_stream,
                    bill_votes_tool_duration_ms=bill_votes_tool_duration_ms,
                    web_search_used=web_search_used_in_stream,
                )
                self._log_query(
                    session_id=session_id,
                    message=message,
                    result=stream_result,
                    page_context=page_context,
                    channel=channel,
                    start_time=_start_time,
                    human_active=human_active,
                    client_ip=client_ip,
                    user_agent=user_agent,
                    visitor_id=visitor_id,
                    conversation_id=conversation_id,
                    session_message_index=session_message_index,
                    conversation_message_index=conversation_message_index,
                    entry_referrer=entry_referrer,
                    page_url=page_url,
                    scroll_depth=scroll_depth,
                    time_on_page=time_on_page,
                    retrieval_result=retrieval_result,
                    button_type=effective_button,
                    cache_hit=False if effective_button else None,
                    timings=timings,
                    token_usage=getattr(chunk, "usage", None),
                    token_usage_expected=True,
                )
                logger.info(
                    "Streaming timings",
                    session_id=session_id,
                    first_token_ms=timings.get_mark("first_token"),
                    model_call_start_ms=timings.get_mark("model_call_start"),
                    phase_ms=timings.phases_ms,
                )
            elif visible or not chunk.text:  # an empty chunk still passes as before; held text waits
                yield StreamChunkData(text=visible, done=False)

    def _build_messages(
        self,
        message: str,
        conversation_history: list[dict] | None,
    ) -> list[dict]:
        """Build the message list for the LLM."""
        messages = []

        # Add conversation history
        if conversation_history:
            for msg in conversation_history[-10:]:  # Keep last 10 messages
                messages.append({
                    "role": msg.get("role", "user"),
                    "content": msg.get("content", ""),
                })

        # Add current message
        messages.append({"role": "user", "content": message})

        return messages

    async def _live_states(self) -> list[str] | None:
        """The broker's active states for the prompt's State line (VOTEBOT-73); None when the broker cannot say."""
        return await self.broker_lookup.get_active_states(_enrichment_deadline.get())

    async def _gather_premodel_context(
        self,
        message: str,
        page_context: PageContext,
        conversation_history: list[dict] | None,
        timings: PhaseTimings,
        voter_choice: VoterChoice | None = None,
    ) -> PreModelContext:
        """Retrieval, and every lookup that does not read its result, run at the same time (VOTEBOT-47).

        The lookups are started first and awaited after retrieval, so the wait before the model is asked is the
        slowest of them, not the sum. They all share the message's one enrichment deadline (the tasks inherit it),
        and a lookup that fails or runs out of time costs only its own context. If retrieval fails, or the caller
        gives up, the lookups still running are cancelled. The bill-info prefetch is the one with a trigger that
        looks at retrieval (`rag_confidence`); that trigger only ever adds cases, so it is asked with the best
        possible confidence first: a "yes" holds whatever retrieval finds and the prefetch starts now, with no
        call that could turn out unneeded. A trigger that would say "yes" only for a low confidence is asked
        again once retrieval is in, and then runs after it, as it always did. Phase durations now overlap: they
        add up to more than the wait.
        """
        lookups: list[asyncio.Future] = []

        def start(name: str, make_coro):
            async def run():
                with timings.phase(name):
                    try:
                        return await make_coro()
                    except Exception as e:  # noqa: BLE001 -- a lookup costs its own context, never the answer
                        logger.error("Lookup failed; answering without it", lookup=name, error=str(e))
                        return ""

            task = asyncio.ensure_future(run())
            lookups.append(task)
            return task

        carried: list[BillCandidate] = []  # the bills retrieval matched for a typed number (filled once retrieval is in)
        resolution = BillResolution()

        async def prefetch_bill_info() -> tuple[str, int]:
            began = time.perf_counter()
            context = await self._prefetch_bill_info(
                message, page_context, conversation_history,
                bill_candidates=carried, voter_choice=voter_choice, resolution=resolution,
            )  # fmt: skip
            return context, int((time.perf_counter() - began) * 1000)

        try:
            is_dispute = self._is_dispute_or_correction(message)
            logger.info(
                "Checking dispute/verification trigger",
                message=message[:50],
                is_dispute=is_dispute,
                page_type=page_context.type if page_context else None,
            )

            bill_info_task = None
            # A typed number on a general page with no session: the bills retrieval matches say which session, so the
            # pre-fetch waits for retrieval (it still runs at the same time as the other lookups).
            waits_for_retrieval = self._bill_session_comes_from_retrieval(message, page_context, voter_choice)
            if not waits_for_retrieval and self._should_use_bill_votes_tool(message, page_context, conversation_history):
                bill_info_task = start("bill_info_prefetch", prefetch_bill_info)

            if self.settings.bill_filter_key == "ocd_bill_id":
                legislator_task = start(
                    "legislator_lookup", lambda: self._legislator_context_from_api_v3(message, page_context)
                )
            elif page_context and page_context.type == "bill":
                legislator_task = start("legislator_lookup", lambda: self._prefetch_legislator_info(message))
            else:
                legislator_task = None

            vote_task = webflow_task = org_task = org_bill_task = broker_task = None
            if is_dispute:
                logger.info("Dispute detected, attempting vote verification")
                vote_task = start(
                    "vote_verification",
                    lambda: self._verify_legislator_vote(
                        message=message, page_context=page_context, conversation_history=conversation_history
                    ),
                )
                if page_context and page_context.type in ("bill", "legislator", "organization"):
                    webflow_task = start("webflow_verification", lambda: self._verify_from_webflow(page_context))
            if page_context and page_context.type == "bill" and self._is_org_position_query(message):
                org_task = start("org_positions", lambda: self._prefetch_bill_org_positions(page_context))
            if page_context and page_context.type == "organization" and self._is_bill_position_query(message):
                org_bill_task = start("org_bill_positions", lambda: self._prefetch_org_bill_positions(page_context))
            if self._wants_bill_broker_data(page_context):
                broker_task = start(
                    "bill_broker_data", lambda: self._prefetch_bill_broker_data(message, page_context)
                )
            # Step 2i: DDP's constituent-alignment scorecard of the page's legislator, started with the others (VOTEBOT-60)
            scorecard_task = None
            if self._wants_legislator_scorecard(page_context):
                scorecard_task = start(
                    "legislator_scorecard", lambda: self._prefetch_legislator_scorecard(message, page_context)
                )

            # Step 2j: the bills the page's legislator sponsors, always given on their page (VOTEBOT-103)
            sponsored_task = None
            if self._wants_legislator_scorecard(page_context):
                sponsored_task = start(
                    "legislator_sponsored", lambda: self._prefetch_legislator_sponsored(page_context)
                )

            # Step 1: Retrieve relevant context (the lookups above run meanwhile)
            with timings.phase("retrieval"):
                retrieval_result = await self.retrieval.retrieve(query=message, page_context=page_context)

            # Step 2: Format retrieved context
            retrieved_context = format_retrieved_chunks(
                [
                    {"id": chunk.id, "content": chunk.content, "metadata": chunk.metadata}
                    for chunk in retrieval_result.chunks
                ],
                current_document_id=retrieval_result.current_document_id,
            )
            if retrieval_result.notes:
                retrieved_context = "\n\n".join([*retrieval_result.notes, retrieved_context])
            rag_confidence = self._calculate_rag_confidence(retrieval_result)
            pre = PreModelContext(retrieval_result, retrieved_context, rag_confidence)
            carried.extend(retrieval_result.bill_candidates)

            # Step 2b: the live bill info (the page's bill, or a bill named in the message)
            if bill_info_task is None and self._should_use_bill_votes_tool(message, page_context, conversation_history):
                bill_info_task = start("bill_info_prefetch", prefetch_bill_info)  # the typed-number case that waited
            if bill_info_task is not None:
                pre.bill_info_context, pre.bill_votes_tool_duration_ms = (await bill_info_task) or ("", None)
                # Tool counts as "used" only if prefetch actually returned live data -- an empty result means the
                # resolution didn't find a bill or OpenStates had nothing.
                pre.bill_votes_tool_used = bool(pre.bill_info_context)
                if resolution.ask is not None:
                    pre.ask = await self._build_ask(message, resolution)
                    return pre
                if pre.bill_info_context:
                    logger.info(
                        "Pre-fetched bill info for streaming",
                        has_info=True,
                        duration_ms=pre.bill_votes_tool_duration_ms,
                    )

            # Step 2c: legislator info if the query mentions a person
            if legislator_task is not None:
                pre.legislator_info_context = await legislator_task
                if pre.legislator_info_context:
                    logger.info("Pre-fetched legislator info for streaming")

            # Step 2d: a disputed or checked vote, fetched directly from OpenStates
            if vote_task is not None:
                pre.vote_verification_context = await vote_task
                if pre.vote_verification_context:
                    logger.info("Vote verification successful", context_length=len(pre.vote_verification_context))
                else:
                    logger.warning(
                        "Vote verification returned empty - could not find legislator or vote", message=message[:50]
                    )

            # Steps 2e to 2h: organization positions, CMS verification, and DDP's analysis of the bill
            if org_task is not None:
                pre.org_positions_context = await org_task
            if org_bill_task is not None:
                pre.org_bill_positions_context = await org_bill_task
            if webflow_task is not None:
                pre.webflow_verification_context = await webflow_task
            if broker_task is not None:
                pre.bill_broker_context = await broker_task
            if scorecard_task is not None:
                pre.legislator_scorecard_context = await scorecard_task
            if sponsored_task is not None:
                pre.legislator_sponsored_context = await sponsored_task
            return pre
        finally:
            await cancel_and_wait(lookups)

    def _bill_session_comes_from_retrieval(
        self, message: str, page_context: PageContext, voter_choice: VoterChoice | None
    ) -> bool:
        """True when the session of a typed bill number can only come from what retrieval matched (VOTEBOT-95): the
        canonical-id index, a general page that names no session, a bill number in the message, and no fresh answer."""
        return bool(
            self.settings.bill_filter_key == "ocd_bill_id"
            and page_context.type == "general"
            and not page_context.session
            and not (voter_choice is not None and voter_choice.fresh)
            and find_bill_reference(message, whole_word=False)
        )

    async def _build_ask(self, message: str, resolution: BillResolution) -> AskTurn:
        """The which-session question for the candidates the pre-fetch could not choose between. One read of the state's
        session list (3 s at most) words it; without the list the plain session codes are used."""
        sessions: dict[str, dict] = {}
        try:
            entries = await asyncio.wait_for(
                self.bill_votes.get_jurisdiction_sessions(resolution.state),
                min(ASK_SESSION_LIST_SECONDS, _enrichment_budget_left()),
            )
            sessions = {str(e["identifier"]): e for e in entries}
        except Exception as e:  # noqa: BLE001 -- the question is asked anyway, with the codes
            resolution.fallback_reasons.append("session_list_error")
            logger.warning("session_list_error", error_type=type(e).__name__)
        text, pending = build_question(resolution.state, resolution.bill_number, resolution.ask.candidates, sessions)
        pending["original_message"] = message
        logger.info(
            "bill_resolution",
            ask_outcome="asked",
            state=resolution.state,
            candidates=len(resolution.ask.candidates),
            fallback_reasons=resolution.fallback_reasons,
        )
        return AskTurn(text, pending)

    async def initial_bill_search(self, words: str, state: str) -> list[BillCandidate]:
        """The ONE search after an unclear reply (decision 11): bills of the question's state that fit the voter's words,
        one per bill, each with its own session. Fails to an empty list (the caller then lists the stored candidates)."""
        try:
            results = await asyncio.wait_for(
                self.retrieval.vector_store.query(
                    query=words,
                    top_k=30,
                    filter={"document_type": "bill-text", "jurisdiction": state.upper()},
                ),
                INITIAL_SEARCH_SECONDS,
            )
        except Exception as e:  # noqa: BLE001 -- never an error for the voter
            logger.warning("initial_search_error", error_type=type(e).__name__)
            return []
        found: dict[str, BillCandidate] = {}
        for r in results:
            meta = r.metadata or {}
            ocd_id = meta.get("ocd_bill_id")
            if ocd_id and ocd_id not in found and r.score >= INITIAL_SEARCH_MIN_SCORE:
                found[ocd_id] = BillCandidate(
                    ocd_bill_id=ocd_id,
                    gov_id=str(meta.get("gov_id") or ""),
                    jurisdiction=state.upper(),
                    session_code=meta.get("session_code") or None,
                    title=meta.get("bill_title") or meta.get("title") or None,
                )
        return list(found.values())

    def _extract_page_info(self, page_context: PageContext) -> dict:
        """Extract page info dict from PageContext."""
        return {
            "id": page_context.id,
            "name": page_context.title,
            "title": page_context.title,
            "jurisdiction": page_context.jurisdiction,
            "session": getattr(page_context, "session", None),
            "url": page_context.url,
        }

    def _own_page_url(self, page_context: PageContext, result) -> str | None:
        """Our page for the bill a live lookup returned, when it is the bill the visitor is on.

        Another bill's session code in OUR url scheme is not known from the live data, so a bill other
        than the page's gets no link rather than a guessed one.
        """
        base = self.settings.ddp_site_base_url
        if not base or page_context.type != "bill" or not page_context.id:
            return None

        def squash(text: str | None) -> str:
            return re.sub(r"\s+", "", text or "").upper()

        if squash(result.bill_identifier) != squash(page_context.id):
            return None
        if (result.jurisdiction or "").lower() != (page_context.jurisdiction or "").lower():
            return None
        # "HB 1" is reused every session: our URL carries the page's session, so only the SAME session's bill
        # gets it (a differently written session code gets no link, never a wrong one)
        if squash(result.session) != squash(page_context.session):
            return None
        return ddp_bill_url(base, page_context.jurisdiction, page_context.session, page_context.id)

    def _cite_chunks_used(
        self,
        response: str,
        citations: list[Citation],
        retrieval_result: RetrievalResult,
        page_context: PageContext,
    ) -> list[Citation]:
        """Citations the model wrote, else the page's own retrieved chunks the answer was built from.

        The model writes an explicit [Source: ...] only some of the time (VOTEBOT-21), so an answer
        built from retrieved text could reach the user with no sources. When it wrote none, cite the
        chunks the answer shares distinctive words with (`core/citations.py`), but ONLY chunks that
        carry the identity the retrieval was pinned to (`filters_applied`: the bill's ocd_bill_id, the
        organization's id, ...). Retrieval also returns organization and legislator chunks found by
        similarity for other questions; word overlap with those is coincidence, and a source link under
        a statement it does not support is worse than none. A general page pins nothing, so it gets no
        fallback citations. An answer that says it does not know gets none either.
        """
        if citations or not self.settings.deterministic_citations:
            return citations
        if any(phrase in response.lower() for phrase in UNCERTAINTY_PHRASES):
            return citations
        scope = {key: value for key, value in retrieval_result.filters_applied.items() if value not in (None, "")}
        if not scope:
            return citations
        # fail closed: a chunk must CARRY every identity key (a missing key is not a match for a null value)
        page_chunks = [
            chunk for chunk in retrieval_result.chunks
            if all(key in chunk.metadata and str(chunk.metadata[key]) == str(value) for key, value in scope.items())
        ]
        page_text = " ".join(filter(None, [page_context.id, page_context.title, page_context.jurisdiction]))
        cited = [
            Citation(
                source=chunk.metadata.get("source", "Unknown"),
                document_id=chunk.id,
                excerpt=chunk.content[:200],
                url=chunk.metadata.get("url"),
                relevance_score=chunk.score,
            )
            for chunk in chunks_used_by(response, page_chunks, page_text)
        ]
        if cited:
            logger.info("Cited retrieved chunks the model did not cite", citations=len(cited), chunks=len(page_chunks))
        return cited

    def _extract_citations(
        self,
        response: str,
        retrieved_chunks: list,
    ) -> list[Citation]:
        """
        Extract citations from the response and match to retrieved chunks.

        Only includes citations that the LLM explicitly referenced in the response.
        This prevents showing irrelevant sources for simple conversational queries.

        Args:
            response: The LLM response
            retrieved_chunks: Chunks that were retrieved

        Returns:
            List of Citation objects
        """
        citations = []

        # Look for citation patterns:
        # 1. [Source: name](url) — preferred explicit format
        # 2. [Source: name] — plain, no URL
        # 3. **Source:** [name](url) — bold header + inline link
        # 4. **Sources:** bullet list — bold header + bullet links on following lines
        # 5. ([name](url)) — OpenAI web search parenthetical inline format
        markdown_pattern = r"\[Source:\s*([^\]]+)\]\(([^)]+)\)"
        plain_pattern = r"\[Source:\s*([^\]]+)\](?!\()"
        # **Source:** [name](url) or **Sources:** [name](url) on same line
        bold_inline_pattern = r"\*\*Sources?:\*\*\s*\[([^\]]+)\]\(([^)]+)\)"
        # ([name](url)) — used by OpenAI web search in responses
        web_search_inline_pattern = r"\(\[([^\]]+)\]\(([^)]+)\)\)"

        markdown_matches = re.findall(markdown_pattern, response)
        plain_matches = re.findall(plain_pattern, response)
        bold_inline_matches = re.findall(bold_inline_pattern, response)
        web_search_inline_matches = re.findall(web_search_inline_pattern, response)

        # Extract [name](url) pairs from **Sources:** bullet list sections
        bullet_matches: list[tuple[str, str]] = []
        sources_block = re.search(r"\*\*Sources?:\*\*[ \t]*\n((?:[ \t]*[-*][ \t]*.+\n?)*)", response)
        if sources_block:
            for m in re.finditer(r"\[([^\]]+)\]\(([^)]+)\)", sources_block.group(1)):
                bullet_matches.append((m.group(1), m.group(2)))

        # All (name, url) pairs from formats that carry a URL
        all_with_urls: list[tuple[str, str]] = (
            markdown_matches + bold_inline_matches + bullet_matches + web_search_inline_matches
        )
        all_source_names: list[str] = [m[0] for m in all_with_urls] + plain_matches

        def _make_citation_from_url(name: str, url: str) -> Citation:
            from urllib.parse import urlparse
            return Citation(
                source=name or urlparse(url).netloc,
                document_id=url,
                excerpt="",
                url=url,
                relevance_score=None,
            )

        # Match citations to retrieved chunks by source name, URL, or doc_id.
        # Fall back to a URL-anchored Citation when no chunk matches — this
        # ensures **Sources:** bullet-list responses get credit even when the
        # display name doesn't align with chunk metadata.
        for name, url in all_with_urls:
            name_lower = name.lower().strip()
            url_lower = url.lower()
            matched_chunk = None
            for chunk in retrieved_chunks:
                chunk_id_lower = chunk.id.lower()
                chunk_source = chunk.metadata.get("source", "").lower()
                chunk_url = chunk.metadata.get("url", "").lower()

                if (name_lower in chunk_source or chunk_source in name_lower or
                        name_lower in chunk_id_lower or chunk_id_lower in name_lower or
                        (chunk_url and (url_lower == chunk_url or
                                        url_lower in chunk_url or
                                        chunk_url in url_lower))):
                    matched_chunk = chunk
                    break

            if matched_chunk:
                citations.append(Citation(
                    source=matched_chunk.metadata.get("source", "Unknown"),
                    document_id=matched_chunk.id,
                    excerpt=matched_chunk.content[:200],
                    url=matched_chunk.metadata.get("url"),
                    relevance_score=matched_chunk.score,
                ))
            else:
                citations.append(_make_citation_from_url(name, url))

        # Handle plain [Source: name] matches (no URL available)
        for source_name in plain_matches:
            source_lower = source_name.lower().strip()
            for chunk in retrieved_chunks:
                chunk_id_lower = chunk.id.lower()
                chunk_source = chunk.metadata.get("source", "").lower()
                if (source_lower in chunk_source or chunk_source in source_lower or
                        source_lower in chunk_id_lower or chunk_id_lower in source_lower):
                    citations.append(Citation(
                        source=chunk.metadata.get("source", "Unknown"),
                        document_id=chunk.id,
                        excerpt=chunk.content[:200],
                        url=chunk.metadata.get("url"),
                        relevance_score=chunk.score,
                    ))
                    break

        # Deduplicate by document_id
        seen_ids: set[str] = set()
        unique_citations = []
        for citation in citations:
            if citation.document_id not in seen_ids:
                seen_ids.add(citation.document_id)
                unique_citations.append(citation)

        return unique_citations

    def _calculate_rag_confidence(self, retrieval_result) -> float:
        """
        Calculate confidence score based on RAG retrieval quality.

        This is used to determine whether to enable web search fallback.

        Args:
            retrieval_result: The retrieval result from the vector store

        Returns:
            Confidence score from 0.0 to 1.0
        """
        # Use actual chunk count (after threshold filtering) not raw retrieval count
        usable_chunks = len(retrieval_result.chunks) if retrieval_result.chunks else 0

        if usable_chunks == 0:
            return 0.0

        # Base confidence from having results
        confidence = 0.3

        # Boost based on number of relevant chunks (using actual usable count)
        if usable_chunks >= 3:
            confidence += 0.2
        elif usable_chunks >= 1:
            confidence += 0.1

        # Boost based on relevance scores of top chunks
        if retrieval_result.chunks:
            top_scores = [c.score for c in retrieval_result.chunks[:3] if c.score]
            if top_scores:
                avg_score = sum(top_scores) / len(top_scores)
                # Scores above 0.7 are highly relevant
                if avg_score > 0.7:
                    confidence += 0.4
                elif avg_score > 0.5:
                    confidence += 0.2
                elif avg_score > 0.3:
                    confidence += 0.1

        return min(1.0, confidence)

    def _calculate_confidence(
        self,
        response: str,
        retrieval_count: int,
        citations: list[Citation],
        web_search_used: bool = False,
        retrieval_result=None,
    ) -> float:
        """
        Calculate confidence score for the response.

        Args:
            response: The LLM response
            retrieval_count: Number of documents retrieved
            citations: Extracted citations
            web_search_used: Whether web search was used
            retrieval_result: The retrieval result with chunk scores

        Returns:
            Confidence score from 0.0 to 1.0
        """
        confidence = 0.5  # Base confidence

        # Graduated retrieval boost based on actual chunk scores
        if retrieval_result and retrieval_result.chunks:
            top_scores = [c.score for c in retrieval_result.chunks[:3] if c.score]
            if top_scores:
                avg_top = sum(top_scores) / len(top_scores)
                confidence += min(avg_top * 0.33, 0.3)
        elif retrieval_count > 0:
            # Fallback if retrieval_result not available
            confidence += 0.15

        # Boost for having citations
        if citations:
            confidence += min(len(citations) * 0.05, 0.2)

        # Boost for citation relevance scores
        if citations:
            avg_relevance = sum(c.relevance_score or 0 for c in citations) / len(citations)
            confidence += avg_relevance * 0.1

        # Boost for web search being used (indicates comprehensive answer)
        if web_search_used:
            confidence += 0.1

        # Penalty for uncertainty phrases
        response_lower = response.lower()
        for phrase in UNCERTAINTY_PHRASES:
            if phrase in response_lower:
                confidence -= 0.15
                break

        return max(0.0, min(1.0, confidence))

    def _check_human_handoff(
        self,
        message: str,
        response: str,
        confidence: float,
    ) -> bool:
        """
        Determine if the conversation should be handed off to a human.

        Args:
            message: The user's message
            response: The generated response
            confidence: Calculated confidence score

        Returns:
            True if human handoff is needed
        """
        message_lower = message.lower()

        # Explicit human request
        human_request_phrases = [
            "speak to a human",
            "talk to a person",
            "real person",
            "human agent",
            "customer service",
            "representative",
        ]
        for phrase in human_request_phrases:
            if phrase in message_lower:
                return True

        # Frustration indicators
        frustration_phrases = [
            "this is useless",
            "doesn't work",
            "stupid bot",
            "not helpful",
            "waste of time",
        ]
        for phrase in frustration_phrases:
            if phrase in message_lower:
                return True

        # Low confidence
        if confidence < 0.3:
            return True

        # Legal advice request
        legal_phrases = ["legal advice", "sue", "lawsuit", "attorney", "lawyer"]
        for phrase in legal_phrases:
            if phrase in message_lower:
                return True

        return False

    def _should_use_bill_votes_tool(
        self,
        message: str,
        page_context=None,
        conversation_history: list[dict] | None = None,
    ) -> bool:
        """
        Whether the bill's live record is fetched for this message (VOTEBOT-114; the one function for the streaming
        pre-fetch and the non-streaming tool path).

        With the bill votes tool enabled in settings, the record is fetched when the voter is on a bill page (always:
        the page's bill), when a bill number is typed in the message, or when a USER message among the last six messages
        typed one (a follow-up like "and the House?"; the same window `_prefetch_one_bill` reads). No word in the message decides it: not a vote word, not a status
        word, and no retrieval-confidence cutoff.
        """
        if not self.settings.bill_votes_tool_enabled:
            return False

        on_bill_page = bool(page_context and page_context.type == "bill" and page_context.id)
        has_bill_identifier = has_bill_reference(message)

        # Conversational follow-up: when current message lacks a bill identifier,
        # scan USER messages in conversation history. Bot messages are excluded: bot answers can list
        # tangentially-mentioned bills which would otherwise trigger the live tool for a bill the user never asked about.
        has_bill_in_history = False
        if not on_bill_page and not has_bill_identifier and conversation_history:
            for msg in reversed(conversation_history[-6:]):
                if msg.get("role") != "user":
                    continue
                extracted_id, _ = self._extract_bill_from_text(msg.get("content", "") or "")
                if extracted_id:
                    has_bill_in_history = True
                    break

        should_enable = on_bill_page or has_bill_identifier or has_bill_in_history
        logger.info(
            "Bill info tool enabled" if should_enable else "Bill info tool not enabled",
            on_bill_page=on_bill_page,
            has_bill_identifier=has_bill_identifier,
            has_bill_in_history=has_bill_in_history,
        )
        return should_enable

    async def _resolve_bill_from_title(
        self,
        message: str,
        page_context: PageContext | None = None,
    ) -> tuple[str | None, str | None]:
        """
        Resolve a bill identifier from a title/name by searching Pinecone.

        When the user mentions a bill by its common name (e.g., "one big
        beautiful bill act") instead of its number ("HR 1"), search Pinecone
        for matching bill documents and extract the identifier from metadata.

        On the canonical-id index there are no `bill` summary documents, so the bill's text is
        searched instead and the identifier comes from its `gov_id`; a general page that names a
        jurisdiction (and session) limits the search to it.

        Args:
            message: The user's message containing a bill title
            page_context: Optional page context, used for the jurisdiction scope

        Returns:
            Tuple of (bill_identifier, jurisdiction) — either may be None
        """
        message_lower = message.lower()

        # Must contain bill-related terms to warrant a Pinecone search
        bill_terms = ["bill", "act", "resolution", "legislation", "law"]
        has_bill_term = any(term in message_lower for term in bill_terms)

        if not has_bill_term:
            return None, None

        canonical = self.settings.bill_filter_key == "ocd_bill_id"
        search_filter = {"document_type": "bill-text" if canonical else "bill"}
        if canonical and page_context:
            search_filter.update(self.retrieval._legislative_scope(page_context))

        try:
            results = await self.retrieval.vector_store.query(
                query=message,
                top_k=1,
                filter=search_filter,
            )

            if results and results[0].score > 0.7:
                metadata = results[0].metadata
                if canonical:
                    # "HB 363" -> prefix "HB", number "363": the same pieces the legacy path reads
                    parts = (metadata.get("gov_id") or "").split()
                    bill_prefix, bill_number = (parts[0], "".join(parts[1:])) if len(parts) > 1 else ("", "")
                else:
                    bill_prefix = metadata.get("bill_prefix", "")
                    bill_number = metadata.get("bill_number", "")
                jurisdiction = metadata.get("jurisdiction", "")

                if bill_prefix and bill_number:
                    bill_identifier = f"{bill_prefix}{bill_number}"
                    logger.info(
                        "Resolved bill from title via Pinecone",
                        query=message[:50],
                        bill_identifier=bill_identifier,
                        jurisdiction=jurisdiction,
                        score=results[0].score,
                    )
                    return bill_identifier, jurisdiction

        except Exception as e:
            logger.warning("Error resolving bill from title", error=str(e))

        return None, None

    async def _prefetch_bill_info(
        self,
        message: str,
        page_context: PageContext,
        conversation_history: list[dict] | None = None,
        bill_candidates: list[BillCandidate] | None = None,
        voter_choice: VoterChoice | None = None,
        resolution: BillResolution | None = None,
    ) -> str:
        """
        The live record of the page's bill and, on a bill page, of a different bill typed in the message too
        (VOTEBOT-114; at most these two: `find_bill_reference` returns one reference per message). With both, each
        record is labelled so the facts of one are never read as the other's. The typed bill is read in the page's
        state and session unless the message names another state.
        """
        page_bill = await self._prefetch_one_bill(
            message, page_context, conversation_history, bill_candidates, voter_choice, resolution
        )
        typed = find_bill_reference(message, whole_word=False)
        if not (typed and page_context and page_context.type == "bill" and page_context.id):
            return page_bill
        if re.sub(r"\W", "", page_context.id).upper() == typed.compact.upper():
            return page_bill  # the page's own number typed again
        named_state = self._extract_jurisdiction_from_message(message)
        elsewhere = bool(named_state and named_state.upper() != (page_context.jurisdiction or "").upper())
        typed_page = page_context.model_copy(
            update={"type": "general", "id": None, "slug": None, "title": None, **({"session": None} if elsewhere else {})}
        )
        # no `resolution`: a which-session question for the second bill must not replace the page bill's answer
        typed_bill = await self._prefetch_one_bill(message, typed_page, conversation_history, bill_candidates, None, None)
        if not typed_bill:
            return page_bill
        if not page_bill:
            return typed_bill
        return f"### The bill on the visitor's page\n\n{page_bill}\n\n### A bill the visitor typed\n\n{typed_bill}"

    async def _prefetch_one_bill(
        self,
        message: str,
        page_context: PageContext,
        conversation_history: list[dict] | None = None,
        bill_candidates: list[BillCandidate] | None = None,
        voter_choice: VoterChoice | None = None,
        resolution: BillResolution | None = None,
    ) -> str:
        """
        Pre-fetch bill info for streaming responses (one bill).

        Extracts bill identifier from message and fetches from OpenStates
        before streaming begins. Uses three resolution methods:
        1. Regex extraction from current message (e.g., "HR 1")
        2. Pinecone title search (e.g., "one big beautiful bill act")
        3. Conversation history search (e.g., "check how he voted on it")

        Args:
            message: The user's message
            page_context: Context about the current page
            conversation_history: Optional previous messages for fallback

        Returns:
            Formatted bill info string to add to context, or empty string
        """
        bill_identifier = None
        jurisdiction = None

        # On a bill page the page says which bill it is (VOTEBOT-85): its identifier and jurisdiction are used, and the
        # message is never searched for a bill. The widget's "Status & votes" button words its message with the page
        # TITLE ("... for Epstein Files Transparency Act?"), and a Pinecone search on that found another bill with the
        # same title (HR4405 for the page's HR 185). Searching for a bill only makes sense when the user is NOT on that
        # bill's page (methods 1 to 3 below); a bill named in the message on a bill page is answered from the page's.
        on_bill_page = bool(page_context and page_context.type == "bill" and page_context.id)
        if on_bill_page:
            bill_identifier = page_context.id
            if page_context.jurisdiction:
                jurisdiction = page_context.jurisdiction
            logger.info(
                "On a bill page; using page_context.id for pre-fetch",
                bill_identifier=bill_identifier,
                jurisdiction=jurisdiction,
            )

        # Method 1: Extract bill identifier from message (utils/bill_numbers.py)
        reference = None if on_bill_page else find_bill_reference(message, whole_word=False)
        if reference:
            bill_identifier = reference.compact  # "5601e" is bill HB5601E

        # Method 2: Resolve bill from title via Pinecone search
        if not bill_identifier:
            bill_identifier, jurisdiction = await self._resolve_bill_from_title(message, page_context)

        # Method 3: Search USER messages in conversation history for bill identifiers.
        # Bot messages are excluded to avoid resolving to a tangentially-mentioned bill
        # the user never actually asked about (mirrors the same filter applied to
        # _should_use_bill_votes_tool so the firing decision and the resolution agree).
        if not bill_identifier and conversation_history:
            for msg in reversed(conversation_history[-6:]):
                if msg.get("role") != "user":
                    continue
                content = msg.get("content", "")
                extracted_id, extracted_jurisdiction = self._extract_bill_from_text(content)
                if extracted_id:
                    bill_identifier = extracted_id
                    if extracted_jurisdiction:
                        jurisdiction = extracted_jurisdiction
                    logger.info(
                        "Found bill identifier in conversation history for pre-fetch",
                        bill_identifier=bill_identifier,
                    )
                    break

        # A bill the voter just picked from the which-session question or list IS the bill (its own number and state)
        if voter_choice is not None and voter_choice.fresh and not on_bill_page:
            picked = voter_choice.candidate
            picked_reference = find_bill_reference(picked.gov_id, whole_word=False)
            bill_identifier = picked_reference.compact if picked_reference else picked.gov_id.replace(" ", "")
            jurisdiction = picked.jurisdiction or jurisdiction

        # Webflow CMS via slug (legacy index). When we're on a bill page, CMS is
        # the authoritative source for identifier, jurisdiction, AND session-
        # code (e.g. FL "2026D" — current-year inference would 404 these).
        # Always run when on a bill page with a slug; Methods 1-3 still win
        # for identifier so the user can ask about a different bill than the
        # one whose page they're on.
        # Legacy index only (VOTEBOT-52): on the canonical-id index the page already names the bill (identifier,
        # jurisdiction and session, from ddp-next or /content/resolve), so a slug there is never looked up in the
        # CMS (it used to cost a refused request on every message).
        openstates_url_from_cms: str | None = None
        session_from_cms: str | None = None
        if page_context and page_context.type == "bill" and self.settings.bill_filter_key != "ocd_bill_id":
            slug = getattr(page_context, "slug", None)
            if slug:
                try:
                    bill_details = await self.webflow_lookup.get_bill_details(slug=slug)
                    if bill_details.found:
                        if not bill_identifier and bill_details.identifier:
                            bill_identifier = bill_details.identifier.replace(" ", "")
                        if not jurisdiction and bill_details.jurisdiction:
                            jurisdiction = bill_details.jurisdiction
                        if bill_details.session:
                            session_from_cms = bill_details.session
                        if bill_details.openstates_url:
                            openstates_url_from_cms = bill_details.openstates_url
                        logger.info(
                            "Resolved bill from Webflow CMS for pre-fetch",
                            bill_identifier=bill_identifier,
                            jurisdiction=jurisdiction,
                            session=session_from_cms,
                            has_openstates_url=bool(openstates_url_from_cms),
                            slug=slug,
                        )
                except Exception as e:
                    logger.warning("Error resolving bill from slug", slug=slug, error=str(e))

        if not bill_identifier and not openstates_url_from_cms:
            return ""

        # Extract jurisdiction from message or page context (if not already resolved)
        if not jurisdiction:
            jurisdiction = self._extract_jurisdiction_from_message(message)
        if not jurisdiction:
            jurisdiction = page_context.jurisdiction or "US"

        # Session precedence (utils/bill_choice.py, one rule, shared with the get_bill tool): page_context (widget) or CMS
        # session-code, else the bill the voter picked, else the one bill Pinecone matched (its OWN session), else ask the
        # voter when several sessions fit, and only as the last resort the clock-year guess.
        decision = decide_session(
            page_session=getattr(page_context, "session", None) or session_from_cms,
            jurisdiction=jurisdiction,
            bill_identifier=bill_identifier,
            candidates=bill_candidates,
            choice=voter_choice,
        )
        logger.info(
            "bill_resolution",
            source=decision.source,
            state=jurisdiction,
            selected_session=decision.session,
            candidates=len(bill_candidates or []),
            fallback_reasons=[decision.reason] if decision.reason else [],
        )
        if decision.source == "ask" and not openstates_url_from_cms:
            if resolution is not None:
                reference_now = find_bill_reference(message, whole_word=False)
                resolution.ask = decision
                resolution.state = (jurisdiction or "").upper()
                resolution.bill_number = f"{reference_now.prefix} {reference_now.number}" if reference_now else bill_identifier
            return ""
        session = decision.session or ""

        logger.info(
            "Pre-fetching bill info for streaming",
            jurisdiction=jurisdiction,
            session=session,
            bill_identifier=bill_identifier,
            via_cms_url=bool(openstates_url_from_cms),
        )

        try:
            # Prefer the CMS-stored OpenStates URL — it carries the canonical
            # (juris, session, id) tuple, so no inference is needed.
            if openstates_url_from_cms:
                result = await self.bill_votes.get_bill_info_by_url(
                    openstates_url_from_cms
                )
            else:
                result = await self.bill_votes.get_bill_info(
                    jurisdiction=jurisdiction,
                    session=session,
                    bill_identifier=bill_identifier,
                    **({"exact_session": True} if decision.exact else {}),  # a session from the data or the voter
                )

            if result and result.found:
                formatted = self.bill_votes.format_bill_info_document(
                    result, page_url=self._own_page_url(page_context, result)
                )

                # Look up specific legislator's vote to prevent LLM from drowning
                # in hundreds of voter names and guessing incorrectly.
                legislator_vote_context = ""
                legislator_name = None

                if page_context and page_context.type == "legislator" and page_context.title:
                    # Legislator pages: name is in page context
                    legislator_name = page_context.title
                else:
                    # Other page types: extract name from message text. The page's own bill title and identifier are
                    # taken out first: "Epstein Files Transparency" is not a legislator (VOTEBOT-85).
                    legislator_name = self._extract_legislator_name(self._without_page_bill_names(message, page_context))
                    # Fall back to conversation history for pronoun resolution ("she", "he")
                    if not legislator_name and conversation_history:
                        for msg in reversed(conversation_history[-6:]):
                            if msg.get("role") == "user":
                                legislator_name = self._extract_legislator_name(
                                    self._without_page_bill_names(msg.get("content", ""), page_context)
                                )
                                if legislator_name:
                                    break

                if legislator_name and result.votes:
                    try:
                        vote_result = self.bill_votes.find_legislator_in_votes(
                            legislator_name=legislator_name,
                            votes=result.votes,
                            bill_identifier=result.bill_identifier,
                        )
                        if vote_result:
                            lines = "\n".join(
                                f"- {v['vote'].upper()}: {(v.get('motion') or 'N/A')[:100]} "
                                f"({v.get('chamber', 'N/A')}, {v.get('date', 'N/A')}, result {(v.get('result') or 'N/A').upper()})"
                                for v in vote_result
                            )
                            legislator_vote_context = (
                                f"## SPECIFIC VOTE LOOKUP RESULT\n\n"
                                f"**{vote_result[0]['legislator']}** on **{vote_result[0]['bill']}**, "
                                f"every recorded vote:\n{lines}\n\n"
                            )
                            logger.info(
                                "Found specific legislator vote during bill pre-fetch",
                                legislator=legislator_name,
                                votes=len(vote_result),
                                bill=bill_identifier,
                            )
                        else:
                            # VOTEBOT-85: this used to say the bill "may not have had a recorded vote yet", which steered
                            # the model to "no vote" on a bill whose votes are listed right below. A name that matches no
                            # voter says nothing about the bill's votes.
                            legislator_vote_context = (
                                f"## SPECIFIC VOTE LOOKUP RESULT\n\n"
                                f"No voter named **{legislator_name}** could be matched in the recorded votes for "
                                f"**{result.bill_identifier}**. That says nothing about whether the bill has votes: "
                                f"the actions and votes listed below are the authoritative OpenStates record, so "
                                f"answer the question from them.\n\n"
                            )
                            logger.info(
                                "Legislator not found in bill votes during pre-fetch",
                                legislator=legislator_name,
                                bill=bill_identifier,
                            )
                    except Exception as e:
                        logger.warning("Error looking up specific legislator vote", error=str(e))

                return f"{legislator_vote_context}## Bill Information from OpenStates API\n\n{formatted}"
            else:
                logger.info(
                    "Bill not found in OpenStates",
                    jurisdiction=jurisdiction,
                    bill_identifier=bill_identifier,
                )
                return ""

        except Exception as e:
            logger.error("Error pre-fetching bill info", error=str(e))
            return ""

    def _is_org_position_query(self, message: str) -> bool:
        """
        Detect if the message is asking about organization positions on a bill.

        Uses the same keyword list as retrieval.py Phase 4a.

        Args:
            message: The user's message

        Returns:
            True if the query is about org positions and the feature is enabled
        """
        if not self.settings.webflow_org_lookup_enabled:
            return False

        message_lower = message.lower()
        org_keywords = [
            "organization", "organizations", "org ", "orgs ",
            "who supports", "who support", "who opposes", "who oppose",
            "which groups", "which organizations",
            "support", "oppose", "backed", "backs", "endorses", "against",
        ]
        return any(kw in message_lower for kw in org_keywords)

    def _is_bill_position_query(self, message: str) -> bool:
        """
        Detect if the message is asking about an organization's bill positions.

        Used when page_context.type == "organization" to trigger Webflow CMS
        pre-fetch of the org's supported/opposed bills.

        Args:
            message: The user's message

        Returns:
            True if the query is about bill positions and the feature is enabled
        """
        if not self.settings.webflow_org_lookup_enabled:
            return False

        message_lower = message.lower()
        bill_keywords = [
            "bill", "bills", "legislation", "legislative",
            "what bills", "which bills",
            "positions on", "stance on", "stances on",
            "support", "supports", "oppose", "opposes",
            "backed", "backs", "endorsed", "endorses",
            "against", "in favor",
        ]
        return any(kw in message_lower for kw in bill_keywords)

    async def _prefetch_org_bill_positions(self, page_context: PageContext) -> str:
        """
        Pre-fetch bill positions from Webflow CMS for an organization.

        Mirrors _prefetch_bill_org_positions but in the reverse direction:
        given an org page, fetch the bills it supports/opposes.

        Args:
            page_context: Organization page context with webflow_id and/or slug

        Returns:
            Formatted bill positions string, or empty string on failure
        """
        if self.settings.bill_filter_key == "ocd_bill_id":
            return await self._prefetch_org_bill_positions_from_broker(page_context)

        webflow_id = getattr(page_context, "webflow_id", None)
        slug = getattr(page_context, "slug", None)

        if not webflow_id and not slug:
            logger.debug("No webflow_id or slug in page_context for org bill lookup")
            return ""

        logger.info(
            "Pre-fetching org bill positions from Webflow CMS",
            webflow_id=webflow_id,
            slug=slug,
        )

        try:
            result = await self.webflow_lookup.get_org_bill_positions(
                webflow_id=webflow_id,
                slug=slug,
            )
            if result.found:
                formatted = format_org_bill_positions_context(result)
                if formatted:
                    logger.info(
                        "Webflow org bill positions fetched successfully",
                        supported=len(result.supported_bills),
                        opposed=len(result.opposed_bills),
                    )
                return formatted
            return ""
        except Exception as e:
            logger.error("Error pre-fetching org bill positions from Webflow", error=str(e))
            return ""

    @staticmethod
    def _broker_org_id(page_context: PageContext) -> str | None:
        """The broker's organization id: an all-digit `page_context.id` (the same rule retrieval
        uses to pin an organization on the canonical-id index)."""
        org_id = getattr(page_context, "id", None)
        return org_id if org_id and org_id.isdigit() else None

    async def _prefetch_org_bill_positions_from_broker(self, page_context: PageContext) -> str:
        """Canonical-id index: the bills an organization supports or opposes, from ddp-broker-py."""
        org_id = self._broker_org_id(page_context)
        if not org_id:
            logger.debug("No broker organization id in page_context for org bill lookup")
            return ""
        deadline = _enrichment_deadline.get()
        try:
            org, positions = await asyncio.wait_for(
                asyncio.gather(
                    self.broker_lookup.get_org_details(org_id, deadline),
                    self.broker_lookup.get_org_bill_positions(org_id, deadline),
                ),
                _enrichment_budget_left(),
            )
        except asyncio.TimeoutError:
            logger.warning("Broker org positions took too long; answering without them", org_id=org_id)
            return ""
        return format_org_bill_positions(org, positions, self.settings.ddp_site_base_url)

    def _wants_bill_broker_data(self, page_context: PageContext | None) -> bool:
        """A bill page on the canonical-id index that names the bill (the broker keys its analysis by jurisdiction,
        session and identifier, and its scorecard by the OpenStates id) and a broker to ask."""
        return bool(
            page_context
            and page_context.type == "bill"
            and self.settings.bill_filter_key == "ocd_bill_id"
            and self.settings.ddp_broker_api_root
            and ((page_context.jurisdiction and page_context.session and page_context.id) or page_context.ocd_bill_id)
        )

    @staticmethod
    async def _settled_broker(name: str, call):
        """One broker lookup's result, or None: a slow or failing one costs only its own context, not the other
        lookups' and never the answer. It has the message's remaining enrichment budget."""
        try:
            return await asyncio.wait_for(call, _enrichment_budget_left())
        except asyncio.TimeoutError:
            logger.warning("Broker lookup took too long; answering without it", lookup=name)
        except Exception as e:  # noqa: BLE001 -- a broker problem costs the extra context, never the answer
            logger.error("Broker lookup failed; answering without it", lookup=name, error=str(e))
        return None

    def _wants_legislator_scorecard(self, page_context: PageContext | None) -> bool:
        """A legislator page on the canonical-id index whose `id` is the OpenStates person id (`ocd-person/<uuid>`,
        which ddp-next will send once the broker exposes it) and a broker to ask. Without that id there is no
        scorecard lookup: the name lookup of `_legislator_context_from_api_v3` is what answers."""
        return bool(
            page_context
            and page_context.type == "legislator"
            and self.settings.bill_filter_key == "ocd_bill_id"
            and self.settings.ddp_broker_api_root
            and bare_uuid(page_context.id, "ocd-person/")
        )

    async def _prefetch_legislator_scorecard(self, message: str, page_context: PageContext) -> str:
        """DDP's constituent-alignment scorecard of the page's legislator, when the message asks how their votes
        compare with their voters. Same time budget and fallbacks as the other broker lookups."""
        if not asks_about_alignment(message, LEGISLATOR_ALIGNMENT_ALSO):
            return ""
        card = await self._settled_broker(
            "legislator scorecard",
            self.broker_lookup.get_legislator_scorecard(page_context.id, _enrichment_deadline.get()),
        )
        return format_legislator_scorecard(card)

    async def _prefetch_legislator_sponsored(self, page_context: PageContext) -> str:
        """The first page of the bills the page's legislator sponsors (both roles, with the totals), from the broker. On a failure
        the text is the "could not be retrieved, do not list from memory" note, never empty: the prompt promises sponsored
        bills, so a model with no data would answer from memory."""
        result = await self._settled_broker(
            "legislator sponsored bills",
            self.broker_lookup.get_legislator_sponsored_bills(page_context.id, _enrichment_deadline.get()),
        )
        # a failure is already logged once where it happens (`_get` for a 404, 503 or transport error, `_settled_broker`
        # for a timeout or an exception), so no second line is written here
        return format_sponsored_bills(result)

    async def _prefetch_bill_broker_data(self, message: str, page_context: PageContext) -> str:
        """DDP's LegBot analysis of the page's bill, its concept poll when the message asks about it and its
        constituent-alignment scorecard when the message asks about that, from ddp-broker-py. One time budget with
        the other lookups; a slow or failing broker costs the extra context, never the answer."""
        deadline = _enrichment_deadline.get()
        args = (page_context.jurisdiction, page_context.session, page_context.id, deadline)
        asks_about_poll = bool(POLL_QUERY.search(message))
        asks_about_scorecard = asks_about_alignment(message) and bool(bare_uuid(page_context.ocd_bill_id, "ocd-bill/"))

        settled = self._settled_broker
        analysis, poll, scorecard = await asyncio.gather(
            settled("bill analysis", self.broker_lookup.get_bill_analysis(*args)),
            settled("concept poll", self.broker_lookup.get_concept_poll(*args)) if asks_about_poll else asyncio.sleep(0),
            settled("bill scorecard", self.broker_lookup.get_bill_scorecard(page_context.ocd_bill_id, deadline))
            if asks_about_scorecard
            else asyncio.sleep(0),
        )
        parts = [
            format_bill_analysis(analysis),
            format_concept_poll(poll if asks_about_poll else None),
            format_bill_scorecard(scorecard if asks_about_scorecard else None),
        ]
        return "\n\n".join(p for p in parts if p)

    async def _prefetch_bill_org_positions_from_broker(self, page_context: PageContext) -> str:
        """Canonical-id index: organizations' positions on this bill, from ddp-broker-py. The bill
        is named by its page (`id` is the identifier, e.g. "HB 219", with jurisdiction and session)."""
        try:
            positions = await asyncio.wait_for(
                self.broker_lookup.get_bill_org_positions(
                    page_context.jurisdiction, page_context.session, page_context.id, _enrichment_deadline.get()
                ),
                _enrichment_budget_left(),
            )
        except asyncio.TimeoutError:
            logger.warning("Broker bill positions took too long; answering without them")
            return ""
        return format_bill_org_positions(positions)

    async def _prefetch_bill_org_positions(self, page_context: PageContext) -> str:
        """
        Pre-fetch organization positions from Webflow CMS for a bill.

        Follows the pre-fetch pattern used by _prefetch_bill_info and
        _verify_legislator_vote — fetches authoritative data before
        LLM generation begins.

        Args:
            page_context: Bill page context with webflow_id and/or slug

        Returns:
            Formatted org positions string, or empty string on failure
        """
        if self.settings.bill_filter_key == "ocd_bill_id":
            return await self._prefetch_bill_org_positions_from_broker(page_context)

        webflow_id = getattr(page_context, "webflow_id", None)
        slug = getattr(page_context, "slug", None)

        if not webflow_id and not slug:
            logger.debug("No webflow_id or slug in page_context for org lookup")
            return ""

        logger.info(
            "Pre-fetching bill org positions from Webflow CMS",
            webflow_id=webflow_id,
            slug=slug,
        )

        try:
            result = await self.webflow_lookup.get_bill_org_positions(
                webflow_id=webflow_id,
                slug=slug,
            )
            if result.found:
                formatted = format_org_positions_context(result)
                if formatted:
                    logger.info(
                        "Webflow org positions fetched successfully",
                        supporting=len(result.supporting_orgs),
                        opposing=len(result.opposing_orgs),
                    )
                return formatted
            return ""
        except Exception as e:
            logger.error("Error pre-fetching org positions from Webflow", error=str(e))
            return ""

    async def _verify_legislator_vote(
        self,
        message: str,
        page_context: PageContext | None = None,
        conversation_history: list[dict] | None = None,
    ) -> str:
        """
        Verify a legislator's vote by fetching directly from OpenStates.

        This is triggered when a user disputes or challenges vote information.
        It bypasses RAG and goes directly to the authoritative source.

        Works from any page type or with no page context by extracting bill
        identifiers and jurisdiction from message text or conversation history.

        Args:
            message: The user's message
            page_context: Context about the current page (optional)
            conversation_history: Previous messages to extract context

        Returns:
            Formatted verification result, or empty string if not applicable
        """
        # Extract legislator name from message or conversation
        legislator_name = self._extract_legislator_name(message)

        # If no name in message and we're on a legislator page, use page context title
        if not legislator_name and page_context and page_context.type == "legislator" and page_context.title:
            legislator_name = page_context.title
            logger.debug("Using legislator name from page context", name=legislator_name)

        if not legislator_name and conversation_history:
            # Look in recent conversation for legislator names
            # Prioritize user questions (they contain "did X vote" patterns)
            # then look at assistant responses (they contain "X voted Y" patterns)
            user_messages = []
            assistant_messages = []

            for msg in conversation_history[-6:]:
                content = msg.get("content", "")
                role = msg.get("role", "")
                if role == "user":
                    user_messages.append(content)
                elif role in ("assistant", "agent"):
                    assistant_messages.append(content)

            # First try user messages (most likely to have the name they asked about)
            for content in reversed(user_messages):
                legislator_name = self._extract_legislator_name(content)
                if legislator_name:
                    logger.debug(
                        "Found legislator name in user message",
                        name=legislator_name,
                    )
                    break

            # Then try assistant messages (contains vote results)
            if not legislator_name:
                for content in reversed(assistant_messages):
                    legislator_name = self._extract_legislator_name(content)
                    if legislator_name:
                        logger.debug(
                            "Found legislator name in assistant message",
                            name=legislator_name,
                        )
                        break

        if not legislator_name:
            logger.info("Could not extract legislator name for vote verification")
            return ""

        # Get bill info from page context first, then fall back to message extraction
        # IMPORTANT: Only use page_context.id as bill_identifier when on a BILL page.
        # On legislator pages, page_context.id is the legislator's OpenStates ID,
        # not a bill identifier — using it would cause the lookup to fail silently.
        bill_identifier = None
        jurisdiction = page_context.jurisdiction if page_context else None
        if page_context and page_context.type == "bill":
            bill_identifier = page_context.id

        # If no bill identifier from page context, extract from message text
        if not bill_identifier:
            bill_identifier, msg_jurisdiction = self._extract_bill_from_text(message)
            if msg_jurisdiction and not jurisdiction:
                jurisdiction = msg_jurisdiction

        # If still no bill identifier, search conversation history
        if not bill_identifier and conversation_history:
            for msg in reversed(conversation_history[-6:]):
                content = msg.get("content", "")
                bill_identifier, msg_jurisdiction = self._extract_bill_from_text(content)
                if bill_identifier:
                    if msg_jurisdiction and not jurisdiction:
                        jurisdiction = msg_jurisdiction
                    logger.debug(
                        "Found bill identifier in conversation history",
                        bill_identifier=bill_identifier,
                    )
                    break

        # If still no bill identifier, try resolving from title via Pinecone
        # This handles cases like "he didn't vote yes on the big beautiful bill"
        if not bill_identifier:
            resolved_id, resolved_jurisdiction = await self._resolve_bill_from_title(message, page_context)
            if resolved_id:
                bill_identifier = resolved_id
                if resolved_jurisdiction and not jurisdiction:
                    jurisdiction = resolved_jurisdiction
            # Also try conversation history messages for title resolution
            if not bill_identifier and conversation_history:
                for msg in reversed(conversation_history[-6:]):
                    content = msg.get("content", "")
                    resolved_id, resolved_jurisdiction = await self._resolve_bill_from_title(content, page_context)
                    if resolved_id:
                        bill_identifier = resolved_id
                        if resolved_jurisdiction and not jurisdiction:
                            jurisdiction = resolved_jurisdiction
                        break

        if not bill_identifier:
            logger.info("Could not extract bill identifier for vote verification")
            return ""

        # Default jurisdiction if still unknown
        if not jurisdiction:
            jurisdiction = "US"

        # Determine session
        session = getattr(page_context, "session", None)
        if not session:
            from datetime import datetime
            year = datetime.now().year
            # For federal bills (US jurisdiction), use Congress number instead of year
            # Congress numbers: 119th = 2025-2027, 118th = 2023-2024, etc.
            if jurisdiction and jurisdiction.upper() == "US":
                congress_number = (year - 2025) // 2 + 119
                session = str(congress_number)
            else:
                session = str(year)

        logger.info(
            "Verifying legislator vote from OpenStates",
            legislator=legislator_name,
            bill=bill_identifier,
            jurisdiction=jurisdiction,
            session=session,
        )

        try:
            # Use the lookup_legislator_vote method for direct verification
            result = await self.bill_votes.lookup_legislator_vote(
                legislator_name=legislator_name,
                jurisdiction=jurisdiction,
                session=session,
                bill_identifier=bill_identifier,
            )

            if result:
                # Every vote the member cast on the bill, in the record's order (VOTEBOT-114: none is picked)
                parts = ["## Vote Verification (Direct from OpenStates API)", ""]
                for vote in result:
                    motion = vote.get("motion") or "N/A"
                    parts.append(
                        f"- **{vote['legislator']}** on **{vote['bill']}**: **{vote['vote'].upper()}** "
                        f"(motion: {motion[:100]}; {vote.get('chamber', '').title()}, {vote.get('date', 'N/A')}, "
                        f"result {vote.get('result', 'N/A').upper()})"
                    )
                parts.append("")
                parts.append("*This information is fetched directly from OpenStates.*")

                return "\n".join(parts)
            else:
                # Legislator not found in vote records
                return f"## Vote Verification\n\n**{legislator_name}** was not found in the vote records for **{bill_identifier}** in OpenStates. This could mean they did not vote on this bill, or the name spelling differs from official records."

        except Exception as e:
            logger.error("Error verifying legislator vote", error=str(e))
            return ""

    @staticmethod
    def _without_page_bill_names(text: str, page_context: PageContext | None) -> str:
        """`text` with the bill page's own title and identifier taken out, so neither can be read as a person's name."""
        if not (page_context and page_context.type == "bill"):
            return text
        for name in (getattr(page_context, "title", None), page_context.id):
            if name:
                text = re.sub(re.escape(name), " ", text, flags=re.IGNORECASE)
        return text

    def _extract_legislator_name(self, text: str) -> str | None:
        """
        Extract a potential legislator name from text.

        Args:
            text: Text to search for names

        Returns:
            Extracted name or None
        """
        # Try multiple extraction methods in order of specificity

        # Method 1: Look for "X voted Y" pattern (most reliable in vote context)
        import re
        vote_pattern = re.search(
            r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s+voted\s+(yes|no|yea|nay)",
            text,
            re.IGNORECASE,
        )
        if vote_pattern:
            return vote_pattern.group(1)

        # Method 2: Look for "Name (Party-State)" pattern like "Moody (R-FL)"
        party_state_pattern = re.search(
            r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s*\([RDI]-[A-Z]{2}\)",
            text,
        )
        if party_state_pattern:
            return party_state_pattern.group(1)

        # Method 3: Look for "did/how did Name vote" pattern
        question_pattern = re.search(
            r"(?:how\s+)?did\s+([A-Za-z]+(?:\s+[A-Za-z]+)?)\s+vote",
            text,
            re.IGNORECASE,
        )
        if question_pattern:
            name = question_pattern.group(1)
            # Filter out common words
            if name.lower() not in {"she", "he", "they", "the", "this", "that"}:
                # Title case the name
                return " ".join(w.capitalize() for w in name.split())

        # Method 4: Capitalized name patterns (First Last or just Last)
        common_words = {
            "how", "did", "what", "about", "the", "this", "vote", "on", "and",
            "senator", "rep", "representative", "congressman", "congresswoman",
            "she", "he", "they", "is", "a", "us", "u.s.", "that", "way", "no",
            "there", "can", "be", "sure", "verify", "check", "wrong", "right",
            "actually", "really", "tell", "me", "all", "who", "why", "when",
            "does", "bill", "act", "hr", "hb", "sb", "one", "big", "beautiful",
            "yes", "yea", "nay", "not", "voted", "according", "official",
            "apologies", "thank", "you", "result", "result:", "your", "let",
            "sources", "source", "source:", "digital", "democracy", "project",
            "as", "at", "in", "if", "it", "or", "but", "for", "with", "from",
            "has", "have", "had", "was", "were", "are", "been", "being",
            "however", "therefore", "furthermore", "additionally", "currently",
            "also", "based", "please", "note", "here", "possible", "reasons",
            # VOTEBOT-85: "But this page says it passed the Senate" looked up a legislator called "Senate"
            "senate", "house", "congress", "assembly", "legislature", "committee", "governor", "president",
        }

        words = text.split()
        sentence_end = (".", "?", "!", ":")
        runs: list[tuple[list[str], bool]] = []  # (the capitalised words, whether the run starts a sentence)
        name_parts: list[str] = []
        starts_sentence = False

        for i, word in enumerate(words):
            # Clean the word
            clean_word = word.strip(".,!?\"'():*#[]")

            # Check if it looks like a name (capitalized, not common)
            if (len(clean_word) > 1 and
                clean_word[0].isupper() and
                clean_word.lower() not in common_words and
                clean_word.isalpha()):
                if name_parts and words[i - 1].endswith(sentence_end):
                    runs.append((name_parts, starts_sentence))  # a sentence ended: the next word starts a new run
                    name_parts = []
                if not name_parts:
                    starts_sentence = i == 0 or words[i - 1].endswith(sentence_end)
                name_parts.append(clean_word)
            elif name_parts:
                # If we had name parts and hit a non-name, stop
                runs.append((name_parts, starts_sentence))
                name_parts = []
        if name_parts:
            runs.append((name_parts, starts_sentence))

        # A lone capitalized word that only starts a sentence is grammar, not a name ("Yeah", "Which", "However"):
        # VOTEBOT-85 saw "Yeah" and "Which" looked up as legislators. Two or more words, or a word inside a
        # sentence, still count; the first run that qualifies is the candidate.
        for parts, at_start in runs:
            if len(parts) == 1 and at_start:
                continue
            return " ".join(parts)

        return None

    @staticmethod
    def _candidate_person_name(message: str) -> str | None:
        """A person's name guessed from a message: its capitalised words that are not common ones
        (e.g. "How did Ashley Moody vote?" -> "Ashley Moody"), or None."""
        common_words = {
            "how", "did", "what", "about", "the", "this", "vote", "on", "and",
            "senator", "rep", "representative", "congressman", "congresswoman",
            "she", "he", "they", "is", "a", "us", "u.s."
        }
        name_parts = [w for w in message.split() if len(w) > 1 and w[0].isupper() and w.lower() not in common_words]
        return " ".join(name_parts) or None

    @staticmethod
    def _name_after_asks_who(message: str) -> list[str]:
        """The words after "Who is" / "Tell me about", up to a word that ends a name, in title case
        ("who is nancy pelosi and which district..." -> ["Nancy", "Pelosi"]); at most three."""
        words: list[str] = []
        for raw in ASKS_WHO.sub("", message, count=1).split():
            stripped = raw.strip("?.,!;:()\"'")
            possessive = stripped.lower().endswith(("'s", "\u2019s"))  # "Pelosi's district": the name ends here
            bare = re.sub(r"(?i)['\u2019]s$", "", stripped)
            if not bare or bare.lower() in NAME_BREAKERS:
                break
            words.append(bare.title() if bare.islower() else bare)
            if possessive or len(words) == 3 or raw[-1] in "?.,!;:":
                break
        return words

    @classmethod
    def _legislator_name_in(cls, message: str, require_cue: bool) -> str | None:
        """A name in the message worth a live `/people` lookup, or None.

        The capitalised words of a message are only a guess at a name ("Summarize this bill" gives
        "Summarize"), and each guess costs a live call, so: acronyms (HB, AARP), state names, titles
        and question words are dropped, and unless the message has a legislator cue ("senator",
        "representative"...) or opens by asking who someone is ("Who is ...", also in lower case), the
        name must be at least two words ("How did Ashley Moody vote?").
        `require_cue` demands the cue.
        """
        asks_who = bool(ASKS_WHO.match(message))
        cued = bool(LEGISLATOR_CUES.search(message)) or asks_who
        if require_cue and not cued:
            return None

        def keep(words: list[str]) -> list[str]:
            return [t for t in (w.strip("?.,!;:()\"'") for w in words)
                    if t and not t.isupper() and t.lower() not in US_STATES | NAME_STOPWORDS]

        guess = cls._candidate_person_name(message)
        tokens = keep(guess.split()) if guess else []
        if asks_who and not tokens:
            tokens = keep(cls._name_after_asks_who(message))  # typed in lower case
        first_word = message.split()[0].strip("?.,!") if message.split() else ""
        if not cued and len(tokens) >= 3 and tokens[0] == first_word:
            tokens = tokens[1:]  # "Tell Ashley Moody ..." -> "Ashley Moody"
        if len(tokens) < (1 if cued else 2):
            return None
        return " ".join(tokens)

    async def _legislator_context_from_api_v3(self, message: str, page_context: PageContext | None) -> str:
        """Legislator facts read live from api-v3 (canonical-id index: legislators are not embedded).

        A legislator page is answered about its legislator: by OpenStates person id when
        `page_context.id` is one ("ocd-person/..."), else by the page's title (the name). On every
        other page a name in the message is looked up (VOTEBOT-24: a general page used to answer
        "Who is Nancy Pelosi?" from the model's memory): with a legislator cue ("senator", ...) one
        word is enough, without one it must be two, so an ordinary question that happens to contain a
        capitalised word is not sent to api-v3. Several matches are listed for the model to ask which
        one; nobody matching says so (and not to answer from memory); a failure or a slow api-v3 costs
        the context, never the answer.
        """
        page_type = page_context.type if page_context else "general"

        async def lookup() -> str:
            if page_type == "legislator":
                person_id = page_context.id if (page_context.id or "").startswith("ocd-person/") else None
                if person_id:
                    match = await self.legislators.find_by_id(person_id)
                    return format_legislators(match) if match is not None else UNAVAILABLE
                name, jurisdiction = page_context.title, page_context.jurisdiction
            else:
                # Any page may name a legislator, with or without a cue word ("Who is Nancy Pelosi?", "How did
                # Ashley Moody vote?"); an uncued name must be two words, see _legislator_name_in
                name, jurisdiction = self._legislator_name_in(message, require_cue=False), None
            if not name:
                return ""
            match = await self.legislators.find_by_name(name, jurisdiction)
            typed_state = None if page_type == "legislator" else self._extract_jurisdiction_from_message(message)
            match = await self._complete_candidates(name, typed_state, match)
            if " " not in name and not LEGISLATOR_CUES.search(message):
                # One bare word after "Who is" ("Tell me about Jordan") may be a country, a company, a surname
                # shared by many: trusted only when it names exactly one person; otherwise nothing is added
                one = match is not None and len(match.people) == 1 and match.total == 1
                return format_legislators(match, asked=name) if one else ""
            if match is None:  # api-v3 failing: the model is told so
                return UNAVAILABLE
            # no people is a name that is nobody (or a typo: api-v3 matches substrings, not misspellings), and the
            # model is told not to supply that person's role, party or district from memory
            return format_legislators(match, asked=name, typed_state=typed_state or "") or NO_MATCH.format(asked=name)

        try:
            return await asyncio.wait_for(lookup(), _enrichment_budget_left())
        except asyncio.TimeoutError:
            logger.warning("Legislator lookup took too long; telling the model it is unavailable")
            return UNAVAILABLE

    async def _complete_candidates(self, name: str, state: str | None, first: PeopleMatch | None) -> PeopleMatch | None:
        """VOTEBOT-100 (plan step L1): when the first answer was cut short and the voter typed a state, ONE more
        lookup by name and state, so the model sees every person of that state. Nobody is filtered out: the second
        answer's people are added in front of the first's. A failed, late or still-cut-short second call leaves the
        first answer as it was."""
        if not state or first is None or not first.people or first.complete:
            return first
        try:
            # one second short of the hard stop that wraps the whole lookup, so running out of the deadline here
            # keeps the first answer instead of ending the lookup as "unavailable"
            second = await asyncio.wait_for(
                self.legislators.find_by_name(name, state), max(0.1, _enrichment_budget_left() - 1.0))
        except TimeoutError:
            second = None
        if second is None or not second.people or not second.complete:
            logger.info("Legislator second lookup skipped", reason="failed_late_or_cut_short")
            return first
        seen = {p.person_id for p in second.people}
        people = second.people + [p for p in first.people if p.person_id not in seen]
        # the second answer lists the typed state's people, who are part of the first answer's total: the total stays
        # the first answer's, so the list still says that more people match than are shown
        return PeopleMatch(people, max(first.total, len(people)))

    async def _prefetch_legislator_info(self, message: str) -> str:
        """
        Pre-fetch legislator info from OpenStates when a name is mentioned.

        This helps override outdated LLM training data with current info
        (e.g., Ashley Moody is now a Senator, not FL Attorney General).

        Args:
            message: The user's message

        Returns:
            Formatted legislator info string, or empty string
        """
        import httpx

        search_name = self._candidate_person_name(message)
        if not search_name:
            return ""

        logger.info("Looking up legislator info", name=search_name)

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{openstates_base_url(self.settings)}/people",
                    headers=openstates_headers(self.settings),
                    params={"name": search_name, "per_page": 3},
                )

                if response.status_code != 200:
                    return ""

                data = response.json()
                results = data.get("results", [])

                if not results:
                    return ""

                # Format the first matching result
                person = results[0]
                name = person.get("name", search_name)
                party = person.get("party", "")
                current_role = person.get("current_role", {})
                title = current_role.get("title", "")
                district = current_role.get("district", "")
                org_class = current_role.get("org_classification", "")

                # Build context string
                parts = [f"## Current Legislator Information (from OpenStates)"]
                parts.append(f"**{name}** ({party})")
                if title and district:
                    parts.append(f"**Current Role:** {title} - {district}")
                elif title:
                    parts.append(f"**Current Role:** {title}")
                if org_class:
                    chamber = "Senate" if org_class == "upper" else "House" if org_class == "lower" else org_class
                    parts.append(f"**Chamber:** {chamber}")

                parts.append("")
                parts.append("*Note: This is current information from OpenStates. If the RAG data conflicts with this, trust this current information.*")

                logger.info(
                    "Found legislator info",
                    name=name,
                    title=title,
                    district=district,
                )

                return "\n".join(parts)

        except Exception as e:
            logger.warning("Error fetching legislator info", error=str(e))
            return ""

    def _extract_jurisdiction_from_message(self, message: str) -> str | None:
        """Extract state/jurisdiction from message text."""
        message_lower = message.lower()

        state_names = STATE_NAME_TO_CODE

        # Check for state names: whole words, longest first, so "West Virginia" is WV and not the "virginia" inside it
        # (retrieval.py reads the same table, utils/jurisdictions.py).
        # Words of a multi-word name may be separated by spaces, line breaks or a hyphen ("West-Virginia"), so a
        # formatting variant of "west virginia" does not fall through to the "virginia" inside it.
        for state_name in sorted(state_names, key=len, reverse=True):
            name_pattern = r"[\s-]+".join(re.escape(word) for word in state_name.split())
            if re.search(rf"(?<![a-z]){name_pattern}(?![a-z])", message_lower):
                return state_names[state_name]

        # Check for explicit state codes (e.g., "VA HB 2724"). The code must be written in capitals: lower-case "in",
        # "or", "me", "hi", "ok" before a bill number are words ("Who voted in HB 7089?" is not Indiana). The bill
        # prefix may be any case.
        state_code_pattern = rf'\b([A-Z]{{2}})\s+(?i:{BILL_REFERENCE_PATTERN})'
        match = re.search(state_code_pattern, message)
        if match:
            potential_code = match.group(1)
            if potential_code in state_names.values():
                return potential_code

        # Check for federal bill indicators. Whole words only: "us " as a substring is inside "status",
        # "bonus", "campus", "focus", so the Status & votes button sent every Florida bill to the US lookup.
        # The country is "US" written in capitals, spelled out, or lower-case "us" directly before bill/house/senate/hr
        # ("the us bill", "us hr 1"); the pronoun ("tell us about it") does not count. "congressional", "federally" too.
        if (
            re.search(r"(?<!\w)(federal(ly)?|congress(ional)?|u\.s\.|united states)(?!\w)", message_lower)
            or re.search(r"\bUS\b", message)
            or re.search(r"\bus\s+(bills?|house|senate|hr)\b", message_lower)
        ):
            return "US"

        return None

    def _extract_bill_from_text(self, text: str) -> tuple[str | None, str | None]:
        """
        Extract bill identifier and jurisdiction from text.

        Uses the same regex patterns as retrieval.py _extract_bill_from_query()
        for consistency.

        Args:
            text: Text to search for bill identifiers

        Returns:
            Tuple of (bill_identifier, jurisdiction) — either may be None
        """
        if not text:
            return None, None

        text_lower = text.lower()

        # Extract jurisdiction using the same state mappings as retrieval.py
        jurisdiction = self._extract_jurisdiction_from_message(text)

        reference = find_bill_reference(text)
        return (reference.compact if reference else None), jurisdiction

    async def _verify_from_webflow(self, page_context: PageContext) -> str:
        """
        Fetch authoritative details from Webflow CMS for verification.

        Dispatches based on page_context.type to the appropriate detail-lookup
        method. Used when a user disputes or challenges information.

        Args:
            page_context: Page context with type, webflow_id, and/or slug

        Returns:
            Formatted verification context string, or empty string on failure
        """
        if self.settings.bill_filter_key == "ocd_bill_id":
            # Canonical-id index. Only an organization has a database record to check against:
            # a bill's facts are checked against OpenStates by the vote verification, and the
            # broker has no public legislator profile.
            org_id = self._broker_org_id(page_context) if page_context.type == "organization" else None
            if not org_id:
                return ""
            try:
                return format_org_details(
                    await asyncio.wait_for(
                        self.broker_lookup.get_org_details(org_id, _enrichment_deadline.get()),
                        _enrichment_budget_left(),
                    )
                )
            except asyncio.TimeoutError:
                return ""

        webflow_id = getattr(page_context, "webflow_id", None)
        slug = getattr(page_context, "slug", None)

        if not webflow_id and not slug:
            logger.debug("No webflow_id or slug in page_context for Webflow verification")
            return ""

        try:
            if page_context.type == "bill":
                result = await self.webflow_lookup.get_bill_details(
                    webflow_id=webflow_id, slug=slug,
                )
                formatted = format_bill_verification_context(result)

            elif page_context.type == "legislator":
                result = await self.webflow_lookup.get_legislator_details(
                    webflow_id=webflow_id, slug=slug,
                )
                formatted = format_legislator_verification_context(result)

            elif page_context.type == "organization":
                result = await self.webflow_lookup.get_org_details(
                    webflow_id=webflow_id, slug=slug,
                )
                formatted = format_org_verification_context(result)

            else:
                return ""

            if formatted:
                logger.info(
                    "Webflow CMS verification fetched",
                    page_type=page_context.type,
                    webflow_id=webflow_id,
                    slug=slug,
                )
            return formatted

        except Exception as e:
            logger.error(
                "Error fetching Webflow CMS verification",
                page_type=page_context.type,
                error=str(e),
            )
            return ""

    def _should_use_web_search(
        self,
        rag_confidence: float,
        page_context_type: str | None,
        message: str | None = None,
        record_fetched: bool = False,
    ) -> bool:
        """
        Determine if web search should be used based on RAG confidence and query content.

        Args:
            rag_confidence: Confidence score from RAG retrieval
            page_context_type: Type of page context
            message: The user's message (for detecting current events queries)
            record_fetched: A bill record was pre-fetched for this message (VOTEBOT-117). The record is in the
                model's context, so low text-retrieval confidence no longer starts a web search; the
                current-events and dispute triggers are unaffected.

        Returns:
            True if web search should be triggered
        """
        if not self.settings.web_search_enabled:
            return False

        # Use higher threshold for legislator/organization queries
        if page_context_type == "legislator":
            threshold = self.settings.web_search_legislator_confidence_threshold
        elif page_context_type == "organization":
            threshold = self.settings.web_search_organization_confidence_threshold
        else:
            threshold = self.settings.web_search_confidence_threshold

        # Check if RAG confidence is below threshold
        confidence_trigger = rag_confidence < threshold and not record_fetched

        # Check if query is about current/recent events (force web search)
        current_events_trigger = False
        dispute_trigger = False
        if message:
            current_events_trigger = self._is_current_events_query(message)
            dispute_trigger = self._is_dispute_or_correction(message)

        should_search = confidence_trigger or current_events_trigger or dispute_trigger

        if should_search:
            logger.info(
                "Web search triggered",
                rag_confidence=rag_confidence,
                threshold=threshold,
                confidence_trigger=confidence_trigger,
                current_events_trigger=current_events_trigger,
                dispute_trigger=dispute_trigger,
                page_context_type=page_context_type,
            )

        return should_search

    def _is_current_events_query(self, message: str) -> bool:
        """
        Detect if the query is asking about current/recent events.

        Args:
            message: The user's message

        Returns:
            True if the query appears to be about current events
        """
        message_lower = message.lower()

        # Time-related keywords that suggest current events
        current_time_keywords = [
            "2026", "2025",  # Recent years
            "this year", "this month", "this week", "today",
            "recently", "latest", "current", "now",
            "just passed", "just introduced", "newly",
            "january", "february", "march", "april", "may", "june",
            "july", "august", "september", "october", "november", "december",
        ]

        # Action keywords that suggest recent activity
        recent_action_keywords = [
            "what happened", "what's happening", "what is happening",
            "any news", "any updates", "recent news",
            "passed congress", "signed into law", "introduced",
            "being debated", "under consideration",
        ]

        for keyword in current_time_keywords:
            if keyword in message_lower:
                return True

        for phrase in recent_action_keywords:
            if phrase in message_lower:
                return True

        return False

    def _is_dispute_or_correction(self, message: str) -> bool:
        """
        Detect if the user is disputing or correcting previous information.

        When users say things like "that's wrong" or "she is a senator",
        they're indicating our information is outdated. Trigger web search
        to get current information.

        Args:
            message: The user's message

        Returns:
            True if the user appears to be correcting information
        """
        message_lower = message.lower().replace("\u2019", "'")  # a typed curly apostrophe is an apostrophe

        # Explicit dispute phrases
        dispute_phrases = [
            "that's wrong", "that is wrong", "this is wrong",
            "that's incorrect", "that is incorrect", "this is incorrect",
            "that's not true", "that is not true", "this is not true",
            "that's not right", "that is not right", "you're wrong",
            "actually,", "actually she", "actually he",
            "no,", "wrong.", "incorrect.",
            # Strong disagreement
            "no way", "there's no way", "there is no way",
            "that can't be", "that cannot be", "can't be right",
            "doesn't sound right", "doesn't seem right",
            "i don't believe", "i don't think that's",
            "bull", "nonsense", "impossible",
        ]

        # Verification request phrases (user asking to double-check)
        verification_phrases = [
            "be sure", "make sure", "to be sure",
            "double check", "double-check", "doublecheck",
            "recheck", "re-check",
            "verify", "confirm", "check again",
            "try again", "look again",
            "search for", "look up", "look it up",
            "do a web search", "search the web", "web search",
            "check your sources", "check the source",
            "are you sure", "you sure about that",
            "can you verify", "can you confirm",
            "check openstates", "check open states",
            "check congress", "official record",
        ]

        # Correction phrases (user stating what they believe is true about a person): CORRECTION_PHRASES, above.

        for phrase in dispute_phrases:
            if _phrase_in(message_lower, phrase):
                logger.info("Dispute detected, triggering verification", phrase=phrase)
                return True

        for phrase in verification_phrases:
            if _phrase_in(message_lower, phrase):
                logger.info("Verification request detected", phrase=phrase)
                return True

        for phrase in CORRECTION_PHRASES:
            if _phrase_in(message_lower, phrase):
                logger.info("Correction detected, triggering verification", phrase=phrase)
                return True

        return False

    async def _perform_web_search(
        self,
        query: str,
        page_context: PageContext,
    ) -> list[WebSearchResult]:
        """
        Perform web search based on the query and page context.

        Args:
            query: The user's query
            page_context: Context about the current page

        Returns:
            List of web search results
        """
        try:
            # Use specialized search based on page type
            if page_context.type == "bill":
                # Include bill info in search query
                search_query = query
                if page_context.title:
                    search_query = f"{page_context.title} {query}"
                return await self.web_search.search_legislation(search_query)

            elif page_context.type == "legislator":
                search_query = query
                if page_context.title:
                    search_query = f"{page_context.title} {query}"
                return await self.web_search.search_legislator(search_query)

            else:
                # General search
                return await self.web_search.search(query)

        except Exception as e:
            logger.error("Web search failed", error=str(e))
            return []
