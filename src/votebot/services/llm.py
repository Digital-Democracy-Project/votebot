"""OpenAI LLM integration service using the Responses API."""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, AsyncIterator

import structlog
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from votebot.config import Settings, get_settings
from votebot.services.bill_tool import (
    MAX_CALLS_PER_ROUND,
    MAX_TOOL_ROUNDS,
    TOOL_NAME,
    TOOL_SCHEMA,
    BillTool,
)

if TYPE_CHECKING:
    from votebot.services.bill_votes import BillVotesService

logger = structlog.get_logger()

PICK_TEMPERATURE = 0.3  # the reading of a reply to a which-one question (VOTEBOT-110); the value the Q0 comparison ran with
HEALTH_OK_TTL = 60.0  # a healthy check is not repeated for this long
HEALTH_FAIL_TTL = 10.0  # a failed one is retried sooner, so a recovery shows quickly


def _join_response_blocks(response: object) -> str:
    """Extract and join all text blocks from a Responses API response.

    The SDK's output_text convenience property uses "".join() across blocks,
    which drops whitespace at block boundaries. When the API splits a paragraph
    across two blocks the newlines are lost, producing runs like
    "...programs.Potential Impact:". This function inserts "\\n\\n" at any
    boundary where both sides lack whitespace.
    """
    if not hasattr(response, "output"):
        return getattr(response, "output_text", "") or ""

    parts: list[str] = []
    for item in response.output:
        if not hasattr(item, "content"):
            continue
        for block in item.content:
            if hasattr(block, "text") and block.text:
                parts.append(block.text)

    if not parts:
        return ""

    result = parts[0]
    for part in parts[1:]:
        if result and part and not result[-1].isspace() and not part[0].isspace():
            result += "\n\n"
        result += part
    return result


@dataclass
class WebSearchCitation:
    """A citation from web search results."""

    url: str
    title: str
    snippet: str | None = None


@dataclass
class BillVotesToolResult:
    """Result from the bill votes tool."""

    jurisdiction: str
    session: str
    bill_identifier: str
    found: bool
    votes_summary: str | None = None
    cached: bool = False


@dataclass
class LLMResponse:
    """Response from the LLM."""

    content: str
    tokens_used: int
    model: str
    finish_reason: str | None = None
    web_search_used: bool = False
    web_citations: list[WebSearchCitation] = field(default_factory=list)
    response_id: str | None = None  # For stateful conversations
    bill_votes_tool_used: bool = False
    bill_votes_result: BillVotesToolResult | None = None


@dataclass
class StreamChunk:
    """A chunk of streamed LLM response."""

    text: str
    done: bool = False
    web_search_used: bool = False
    # The token usage of the whole answer, on the done chunk only (VOTEBOT-125); not part of equality
    usage: "_AnswerUsage | None" = field(default=None, compare=False)


class PickError(Exception):
    """The model's answer to `pick_one` was not exactly one well-formed `pick` call (VOTEBOT-110). `reason` is a code,
    never text from the model or the voter."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class _AnswerUsage:
    """Token usage the model API reported for one streamed answer, summed over its model rounds (VOTEBOT-119).

    Observability only: `log` writes the one `answer_usage` line. No price is computed here.
    """

    def __init__(self, path: str):
        self.path = path
        self.rounds = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.reported = False

    def add(self, usage: Any) -> None:
        """One finished model round; `usage` is the API's usage object, or None when it gave none."""
        self.rounds += 1
        input_tokens = getattr(usage, "input_tokens", None)
        if input_tokens is None:
            input_tokens = getattr(usage, "prompt_tokens", None)  # Chat Completions names
        output_tokens = getattr(usage, "output_tokens", None)
        if output_tokens is None:
            output_tokens = getattr(usage, "completion_tokens", None)
        if isinstance(input_tokens, int) and isinstance(output_tokens, int):
            self.input_tokens += input_tokens
            self.output_tokens += output_tokens
            self.reported = True

    def log(self) -> None:
        if self.reported:
            logger.info(
                "answer_usage",
                path=self.path,
                input_tokens=self.input_tokens,
                output_tokens=self.output_tokens,
                model_rounds=self.rounds,
            )
        else:
            logger.info("answer_usage", path=self.path, model_rounds=self.rounds, usage="usage not available")


class LLMService:
    """
    Service for interacting with OpenAI's Responses API.

    Uses the Responses API for:
    - Stateful conversations
    - Built-in web search tool
    - Better tool calling with GPT-4.1
    """

    def __init__(self, settings: Settings | None = None):
        """
        Initialize the LLM service.

        Args:
            settings: Application settings. Uses default if not provided.
        """
        self.settings = settings or get_settings()
        self.client = AsyncOpenAI(
            api_key=self.settings.openai_api_key.get_secret_value()
        )
        self.model = self.settings.openai_model
        self.max_tokens = self.settings.openai_max_tokens
        self.temperature = self.settings.openai_temperature
        # the last health check's outcome (when, and the error if it failed); the lock makes checks share one call
        self._health: tuple[float, Exception | None] | None = None
        self._health_lock = asyncio.Lock()

    def _build_tools(
        self,
        enable_web_search: bool = False,
        enable_bill_votes: bool = False,
    ) -> list[dict] | None:
        """Build the tools array for the Responses API."""
        tools = []

        if self.settings.web_search_enabled and enable_web_search:
            web_search_tool = {
                "type": "web_search_preview",
                "search_context_size": self.settings.web_search_context_size,
            }
            tools.append(web_search_tool)

        if self.settings.bill_votes_tool_enabled and enable_bill_votes:
            bill_info_tool = {
                "type": "function",
                "name": "get_bill_info",
                "description": (
                    "Look up information about a specific bill from OpenStates. Use this tool when: "
                    "1) The user asks about a bill that is NOT in your provided context, "
                    "2) The user asks about votes, sponsors, status, or actions for any bill, "
                    "3) You cannot find the bill in your knowledge base. "
                    "This returns title, sponsors, status, recent actions, and voting records. "
                    "Supports all US state bills and federal legislation."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "jurisdiction": {
                            "type": "string",
                            "description": (
                                "Two-letter state code (e.g., 'va' for Virginia, 'fl' for Florida, "
                                "'ca' for California) or 'us' for federal legislation."
                            ),
                        },
                        "session": {
                            "type": "string",
                            "description": (
                                "Legislative session identifier. For states, this is usually the year "
                                "(e.g., '2024', '2025', '2026'). For federal, use Congress number (e.g., '118', '119')."
                            ),
                        },
                        "bill_identifier": {
                            "type": "string",
                            "description": (
                                "The bill number (e.g., 'HB2724', 'SB567', 'HR2'). "
                                "Include the bill type prefix (HB, SB, HR, S, HJ, SJ, etc.)."
                            ),
                        },
                    },
                    "required": ["jurisdiction", "session", "bill_identifier"],
                },
            }
            tools.append(bill_info_tool)

        return tools if tools else None

    def _extract_web_citations(self, response: Any) -> list[WebSearchCitation]:
        """Extract web citations from the response output."""
        citations = []

        try:
            # The Responses API includes annotations with URL citations
            if hasattr(response, 'output') and response.output:
                for item in response.output:
                    # Check for message content with annotations
                    if hasattr(item, 'content') and item.content:
                        for content_block in item.content:
                            if hasattr(content_block, 'annotations'):
                                for annotation in content_block.annotations:
                                    if hasattr(annotation, 'url'):
                                        citations.append(WebSearchCitation(
                                            url=annotation.url,
                                            title=getattr(annotation, 'title', ''),
                                            snippet=getattr(annotation, 'text', None),
                                        ))
        except Exception as e:
            logger.debug(f"Error extracting web citations: {e}")

        return citations

    def _check_web_search_used(self, response: Any) -> bool:
        """Check if web search was used in the response."""
        try:
            if hasattr(response, 'output') and response.output:
                for item in response.output:
                    if hasattr(item, 'type') and item.type == 'web_search_call':
                        return True
        except Exception as e:
            logger.debug(f"Error checking web search usage: {e}")
        return False

    def _extract_function_calls(self, response: Any) -> list[dict]:
        """Extract function calls from the response."""
        function_calls = []
        try:
            if hasattr(response, 'output') and response.output:
                for item in response.output:
                    if hasattr(item, 'type') and item.type == 'function_call':
                        function_calls.append({
                            "id": getattr(item, 'id', ''),
                            "call_id": getattr(item, 'call_id', ''),
                            "name": getattr(item, 'name', ''),
                            "arguments": getattr(item, 'arguments', '{}'),
                        })
        except Exception as e:
            logger.debug(f"Error extracting function calls: {e}")
        return function_calls

    async def _execute_bill_info_tool(
        self,
        arguments: dict,
        bill_votes_service: BillVotesService,
        page_url_for: Callable[[Any], str | None] | None = None,
    ) -> tuple[str, BillVotesToolResult]:
        """Execute the bill info tool and return the result.

        `page_url_for(result)` gives our own page for the bill the lookup returned (None when it is not
        the bill the visitor is on), so the context links to our site, not to OpenStates.
        """
        jurisdiction = arguments.get("jurisdiction", "").lower()
        session = arguments.get("session", "")
        bill_identifier = arguments.get("bill_identifier", "")

        logger.info(
            "Executing bill info tool",
            jurisdiction=jurisdiction,
            session=session,
            bill_identifier=bill_identifier,
        )

        try:
            # Use the new get_bill_info method for full bill details
            result = await bill_votes_service.get_bill_info(
                jurisdiction=jurisdiction,
                session=session,
                bill_identifier=bill_identifier,
            )

            if result and result.found:
                # Format the full bill info for the LLM
                info_text = bill_votes_service.format_bill_info_document(
                    result, page_url=page_url_for(result) if page_url_for else None
                )
                tool_result = BillVotesToolResult(
                    jurisdiction=jurisdiction,
                    session=session,
                    bill_identifier=result.bill_identifier,
                    found=True,
                    votes_summary=info_text,
                    cached=False,
                )
                return info_text, tool_result
            else:
                not_found_msg = (
                    f"Bill {bill_identifier} was not found in OpenStates for {jurisdiction.upper()} "
                    f"session {session}. The bill may not exist, or the identifier may be incorrect. "
                    "Try checking the bill number format (e.g., HB2724 vs HB 2724) or session year."
                )
                tool_result = BillVotesToolResult(
                    jurisdiction=jurisdiction,
                    session=session,
                    bill_identifier=bill_identifier,
                    found=False,
                )
                return not_found_msg, tool_result

        except Exception as e:
            logger.error("Bill info tool execution failed", error=str(e))
            error_msg = f"Error retrieving bill data: {str(e)}"
            tool_result = BillVotesToolResult(
                jurisdiction=jurisdiction,
                session=session,
                bill_identifier=bill_identifier,
                found=False,
            )
            return error_msg, tool_result

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def complete(
        self,
        messages: list[dict],
        system_prompt: str | None = None,
        max_tokens: int | None = None,
        temperature: float | None = None,
        enable_web_search: bool = False,
        enable_bill_votes: bool = False,
        bill_votes_service: BillVotesService | None = None,
        previous_response_id: str | None = None,
        page_url_for: Callable[[Any], str | None] | None = None,
    ) -> LLMResponse:
        """
        Generate a completion using the Responses API.

        Args:
            messages: List of message dicts with 'role' and 'content'
            system_prompt: Optional system prompt (instructions)
            max_tokens: Override default max tokens
            temperature: Override default temperature
            enable_web_search: Whether to enable web search tool
            enable_bill_votes: Whether to enable bill votes lookup tool
            bill_votes_service: Service instance for bill votes lookup
            page_url_for: Maps a live bill result to our own page for it (see _execute_bill_info_tool)
            previous_response_id: ID of previous response for stateful conversation

        Returns:
            LLMResponse with the generated content
        """
        # Build the input from messages
        # For Responses API, we combine messages into the input
        if len(messages) == 1:
            input_text = messages[0].get("content", "")
        else:
            # Format multi-turn as conversation
            input_parts = []
            for msg in messages:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                if role == "user":
                    input_parts.append(f"User: {content}")
                elif role == "assistant":
                    input_parts.append(f"Assistant: {content}")
            input_text = "\n\n".join(input_parts)

        # Build tools
        tools = self._build_tools(enable_web_search, enable_bill_votes)

        # Build request parameters
        params: dict[str, Any] = {
            "model": self.model,
            "input": input_text,
        }

        if system_prompt:
            params["instructions"] = system_prompt

        if tools:
            params["tools"] = tools

        if previous_response_id:
            params["previous_response_id"] = previous_response_id

        if temperature is not None:
            params["temperature"] = temperature
        elif self.temperature:
            params["temperature"] = self.temperature

        if max_tokens:
            params["max_output_tokens"] = max_tokens

        logger.info(
            "Calling OpenAI Responses API",
            model=self.model,
            web_search_enabled=enable_web_search,
            bill_votes_enabled=enable_bill_votes,
            tools_count=len(tools) if tools else 0,
            has_previous_response=previous_response_id is not None,
        )

        # Track tool usage
        bill_votes_tool_used = False
        bill_votes_result: BillVotesToolResult | None = None
        total_tokens = 0

        # Make the API call (with function calling loop)
        max_iterations = 3  # Prevent infinite loops
        for iteration in range(max_iterations):
            response = await self.client.responses.create(**params)

            # Accumulate token usage
            if hasattr(response, 'usage') and response.usage:
                total_tokens += getattr(response.usage, 'total_tokens', 0)

            # Check for function calls
            function_calls = self._extract_function_calls(response)

            if not function_calls:
                # No function calls, we're done
                logger.info(
                    "No function calls in response",
                    iteration=iteration,
                    bill_votes_enabled=enable_bill_votes,
                )
                break

            logger.info(
                "Function calls detected",
                iteration=iteration,
                call_names=[fc["name"] for fc in function_calls],
            )

            # Process function calls
            function_results = []
            for fc in function_calls:
                # Handle both old (get_bill_votes) and new (get_bill_info) tool names
                if fc["name"] in ("get_bill_info", "get_bill_votes") and bill_votes_service:
                    try:
                        args = json.loads(fc["arguments"])
                    except json.JSONDecodeError:
                        args = {}

                    result_text, tool_result = await self._execute_bill_info_tool(
                        args, bill_votes_service, page_url_for
                    )
                    bill_votes_tool_used = True
                    bill_votes_result = tool_result

                    function_results.append({
                        "type": "function_call_output",
                        "call_id": fc["call_id"],
                        "output": result_text,
                    })

            if not function_results:
                break

            # Continue the conversation with function results
            # Use previous_response_id to maintain context
            params["previous_response_id"] = getattr(response, 'id', None)
            params["input"] = function_results

            logger.debug(
                "Continuing with function results",
                iteration=iteration + 1,
                function_count=len(function_results),
            )

        # Extract response content. The SDK's output_text property joins text
        # blocks with "".join(), which drops any whitespace that sat at block
        # boundaries. When the API splits a paragraph across two blocks the
        # trailing/leading newlines can be lost, producing runs like
        # "...programs.Potential Impact:". We extract blocks manually and
        # insert "\n\n" at any boundary where both sides lack whitespace.
        content = _join_response_blocks(response)

        # Check if web search was used and extract citations
        web_search_used = self._check_web_search_used(response)
        web_citations = self._extract_web_citations(response) if web_search_used else []

        # Get response ID for stateful conversations
        response_id = getattr(response, 'id', None)

        logger.debug(
            "OpenAI Responses API response received",
            tokens_used=total_tokens,
            web_search_used=web_search_used,
            bill_votes_tool_used=bill_votes_tool_used,
            citations_count=len(web_citations),
            response_id=response_id,
        )

        return LLMResponse(
            content=content,
            tokens_used=total_tokens,
            model=self.model,
            finish_reason="completed",
            web_search_used=web_search_used,
            web_citations=web_citations,
            response_id=response_id,
            bill_votes_tool_used=bill_votes_tool_used,
            bill_votes_result=bill_votes_result,
        )

    async def complete_with_fallback(
        self,
        messages: list[dict],
        system_prompt: str | None = None,
        max_tokens: int | None = None,
        temperature: float | None = None,
        rag_confidence: float = 1.0,
        previous_response_id: str | None = None,
        page_context_type: str | None = None,
    ) -> LLMResponse:
        """
        Generate a completion, falling back to web search if RAG confidence is low.

        Args:
            messages: List of message dicts with 'role' and 'content'
            system_prompt: Optional system prompt
            max_tokens: Override default max tokens
            temperature: Override default temperature
            rag_confidence: Confidence score from RAG retrieval (0-1)
            previous_response_id: ID of previous response for stateful conversation
            page_context_type: Type of page context ('bill', 'legislator', 'organization', 'general')

        Returns:
            LLMResponse with the generated content
        """
        # Use higher threshold for legislator/organization queries (triggers web search more easily)
        if page_context_type == "legislator":
            threshold = self.settings.web_search_legislator_confidence_threshold
        elif page_context_type == "organization":
            threshold = self.settings.web_search_organization_confidence_threshold
        else:
            threshold = self.settings.web_search_confidence_threshold

        # Determine if we should enable web search
        enable_web_search = (
            self.settings.web_search_on_low_confidence and
            rag_confidence < threshold
        )

        if enable_web_search:
            logger.info(
                "Enabling web search due to low RAG confidence",
                rag_confidence=rag_confidence,
                threshold=threshold,
                page_context_type=page_context_type,
            )

        return await self.complete(
            messages=messages,
            system_prompt=system_prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            enable_web_search=enable_web_search,
            previous_response_id=previous_response_id,
        )

    async def stream(
        self,
        messages: list[dict],
        system_prompt: str | None = None,
        max_tokens: int | None = None,
        temperature: float | None = None,
        enable_web_search: bool = False,
        bill_tool: BillTool | None = None,
    ) -> AsyncIterator[StreamChunk]:
        """
        Stream a completion from the LLM.

        Uses Responses API when web search is enabled, Chat Completions otherwise. With `bill_tool` (given only when
        `streaming_bill_tool_enabled` is on, and ignored when it is off) it uses the Responses API and offers `get_bill`.

        Args:
            messages: List of message dicts with 'role' and 'content'
            system_prompt: Optional system prompt to prepend
            max_tokens: Override default max tokens
            temperature: Override default temperature
            enable_web_search: Enable OpenAI web search tool
            bill_tool: the one get_bill tool (VOTEBOT-93)

        Yields:
            StreamChunk objects with text fragments
        """
        if bill_tool is not None and self.settings.streaming_bill_tool_enabled:
            async for chunk in self._stream_with_bill_tool(
                bill_tool, messages, system_prompt, max_tokens, temperature, enable_web_search
            ):
                yield chunk
            return

        # Use Responses API for web search streaming
        if enable_web_search:
            async for chunk in self._stream_with_responses_api(
                messages=messages,
                system_prompt=system_prompt,
                max_tokens=max_tokens,
                temperature=temperature,
            ):
                yield chunk
            return

        # For non-web-search, use Chat Completions API (better streaming support)
        full_messages = []
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        full_messages.extend(messages)

        logger.debug(
            "Starting OpenAI stream (Chat Completions)",
            model=self.model,
            message_count=len(full_messages),
        )

        # Make the streaming API call using Chat Completions
        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=full_messages,
            max_tokens=max_tokens or self.max_tokens,
            temperature=temperature or self.temperature,
            stream=True,
            stream_options={"include_usage": True},
        )

        # The usage arrives in one last chunk with no choices, AFTER the chunk that has the finish reason, so the loop
        # reads on to the end of the stream and the done chunk goes out then (VOTEBOT-119).
        usage = _AnswerUsage("chat_completions")
        reported = None
        finished = False
        try:
            async for chunk in stream:
                if getattr(chunk, "usage", None):
                    reported = chunk.usage
                if chunk.choices:
                    delta = chunk.choices[0].delta
                    if delta.content:
                        yield StreamChunk(text=delta.content, done=False)

                    # Check for completion
                    if chunk.choices[0].finish_reason:
                        finished = True
        except Exception:
            if not finished:
                raise
            logger.warning("Chat Completions stream broke after the finish reason; the answer is complete")
        usage.add(reported)
        usage.log()
        if finished:
            yield StreamChunk(text="", done=True, usage=usage)

    @staticmethod
    def _responses_input(messages: list[dict], system_prompt: str | None) -> tuple[str, str]:
        """The Responses API streaming input: the last user message, and the instructions (the system prompt plus
        the earlier turns folded in). One place for both streaming variants."""
        # Build input from messages (get the last user message)
        user_message = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                user_message = msg.get("content", "")
                break

        # Build conversation context from history
        conversation_context = ""
        for msg in messages[:-1]:  # All but last message
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "user":
                conversation_context += f"User: {content}\n"
            elif role == "assistant":
                conversation_context += f"Assistant: {content}\n"

        # Combine system prompt with conversation context
        instructions = system_prompt or ""
        if conversation_context:
            instructions = f"{instructions}\n\nPrevious conversation:\n{conversation_context}"
        return user_message, instructions

    async def _stream_with_bill_tool(
        self,
        bill_tool: BillTool,
        messages: list[dict],
        system_prompt: str | None,
        max_tokens: int | None,
        temperature: float | None,
        enable_web_search: bool,
    ) -> AsyncIterator[StreamChunk]:
        """Stream through the Responses API offering the one `get_bill` tool (VOTEBOT-93; switch on only).

        Text goes out as it arrives, so a reply that calls no tool starts as fast as before. When a round ends in a
        `get_bill` call, the tool runs (at most `MAX_CALLS_PER_ROUND`, each under `TOOL_TIMEOUT_SECONDS`) and its output
        goes back in a new round, at most `MAX_TOOL_ROUNDS` times; the round after the last is asked without the
        tool, so it must answer. If the lookup itself fails or times out, or the stream breaks, before any text has
        gone out, the whole answer is given by today's path (the pre-fetched context in the prompt), unchanged.
        """
        user_message, instructions = self._responses_input(messages, system_prompt)
        web_search_tools: list[dict] = [{"type": "web_search_preview"}] if enable_web_search else []
        emitted = False
        web_search_used = False
        previous_response_id: str | None = None
        pending_outputs: list[dict] = []
        logger.info("Starting OpenAI stream with the get_bill tool (Responses API)", model=self.model)
        usage = _AnswerUsage("tool_loop")

        for round_no in range(MAX_TOOL_ROUNDS + 1):
            tools = ([TOOL_SCHEMA] if round_no < MAX_TOOL_ROUNDS else []) + web_search_tools
            params: dict[str, Any] = {
                "model": self.model,
                "input": pending_outputs if round_no else user_message,
                "instructions": instructions if instructions else None,
                "max_output_tokens": max_tokens or self.max_tokens,
                "temperature": temperature or self.temperature,
            }
            if tools:
                params["tools"] = tools
            if previous_response_id:
                params["previous_response_id"] = previous_response_id

            function_calls: list[dict] = []
            finished = False
            try:
                async with self.client.responses.stream(**params) as stream:
                    async for event in stream:
                        event_type = getattr(event, "type", "")
                        if event_type == "response.output_text.delta":
                            if getattr(event, "delta", None):
                                emitted = True
                                yield StreamChunk(text=event.delta, done=False)
                        elif "web_search" in event_type:
                            web_search_used = True
                        elif event_type in ("response.completed", "response.incomplete"):
                            finished = True  # incomplete = the model stopped at its token limit: the text so far is the answer
                            previous_response_id = getattr(event.response, "id", None)
                            usage.add(getattr(event.response, "usage", None))
                            function_calls = self._extract_function_calls(event.response)
                            break
                        elif event_type in ("response.failed", "error"):
                            raise RuntimeError(f"model stream reported {event_type}")
                    if not finished:
                        raise RuntimeError("model stream ended without a final event")
            except Exception as e:  # noqa: BLE001
                logger.error("Streaming with the get_bill tool failed", error_type=type(e).__name__, emitted=emitted)
                if emitted:
                    usage.log()
                    yield StreamChunk(text="", done=True, web_search_used=web_search_used, usage=usage)
                    return
                async for chunk in self.stream(
                    messages=messages, system_prompt=system_prompt, max_tokens=max_tokens,
                    temperature=temperature, enable_web_search=enable_web_search,
                ):
                    yield chunk
                return

            if not function_calls or round_no >= MAX_TOOL_ROUNDS or not previous_response_id:
                usage.log()
                yield StreamChunk(text="", done=True, web_search_used=web_search_used, usage=usage)
                return

            pending_outputs = []
            lookup_failed = False
            for index, call in enumerate(function_calls):
                if call["name"] != TOOL_NAME:
                    text = "That tool does not exist."
                elif index >= MAX_CALLS_PER_ROUND:
                    text = "Too many lookups in one step; use the ones already returned."
                else:
                    outcome = await bill_tool.run(call["arguments"])
                    text = outcome.text
                    lookup_failed = lookup_failed or not outcome.ok
                pending_outputs.append({"type": "function_call_output", "call_id": call["call_id"], "output": text})

            if lookup_failed and not emitted:
                logger.warning("get_bill lookup failed; answering from the pre-fetched context")
                async for chunk in self.stream(
                    messages=messages, system_prompt=system_prompt, max_tokens=max_tokens,
                    temperature=temperature, enable_web_search=enable_web_search,
                ):
                    yield chunk
                return

        usage.log()
        yield StreamChunk(text="", done=True, web_search_used=web_search_used, usage=usage)

    async def _stream_with_responses_api(
        self,
        messages: list[dict],
        system_prompt: str | None = None,
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> AsyncIterator[StreamChunk]:
        """
        Stream using Responses API with web search enabled.

        Args:
            messages: List of message dicts
            system_prompt: Optional system prompt
            max_tokens: Override max tokens
            temperature: Override temperature

        Yields:
            StreamChunk objects
        """
        user_message, instructions = self._responses_input(messages, system_prompt)

        logger.info(
            "Starting OpenAI stream with web search (Responses API)",
            model=self.model,
            web_search=True,
        )

        usage = _AnswerUsage("responses")
        try:
            # Use Responses API with streaming
            _web_search_used = False
            async with self.client.responses.stream(
                model=self.model,
                input=user_message,
                instructions=instructions if instructions else None,
                max_output_tokens=max_tokens or self.max_tokens,
                temperature=temperature or self.temperature,
                tools=[{"type": "web_search_preview"}],
            ) as stream:
                async for event in stream:
                    # Handle different event types from Responses API streaming
                    if hasattr(event, "type"):
                        if event.type == "response.output_text.delta":
                            if hasattr(event, "delta") and event.delta:
                                yield StreamChunk(text=event.delta, done=False)
                        elif "web_search" in event.type:
                            _web_search_used = True
                        elif event.type == "response.completed":
                            usage.add(getattr(event.response, "usage", None))
                            usage.log()
                            yield StreamChunk(text="", done=True, web_search_used=_web_search_used, usage=usage)
                            return

        except Exception as e:
            logger.error("Responses API streaming error, falling back to Chat Completions", error=str(e))
            # Fallback to Chat Completions without web search
            full_messages = []
            if system_prompt:
                full_messages.append({"role": "system", "content": system_prompt})
            full_messages.extend(messages)

            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=full_messages,
                max_tokens=max_tokens or self.max_tokens,
                temperature=temperature or self.temperature,
                stream=True,
            )

            fallback_usage = _AnswerUsage("chat_completions")  # this fallback call is not asked for usage (request unchanged)
            fallback_usage.add(None)
            fallback_usage.log()
            async for chunk in stream:
                if chunk.choices:
                    delta = chunk.choices[0].delta
                    if delta.content:
                        yield StreamChunk(text=delta.content, done=False)
                    if chunk.choices[0].finish_reason:
                        yield StreamChunk(text="", done=True, usage=fallback_usage)
                        break

    async def pick_one(self, instructions: str, user_input: str, choices: list[str]) -> str:
        """One forced function call that picks exactly one of `choices` (VOTEBOT-110, arm M reply reading).

        The only tool is the strict function `pick` whose argument is an enum of `choices`, forced by `tool_choice`, one
        call at most, no web search. Returns the `choice` of the single call. Raises `PickError` when the answer is not
        exactly one well-formed `pick` call; an API error propagates. The caller owns the timeout (it cancels this call).
        """
        tool = {
            "type": "function", "name": "pick", "description": "Record which listed item the voter chose.", "strict": True,
            "parameters": {
                "type": "object", "properties": {"choice": {"type": "string", "enum": list(choices)}},
                "required": ["choice"], "additionalProperties": False,
            },
        }
        response = await self.client.responses.create(
            model=self.model, instructions=instructions, input=user_input, tools=[tool],
            tool_choice={"type": "function", "name": "pick"}, parallel_tool_calls=False,
            max_output_tokens=60, temperature=PICK_TEMPERATURE,
        )
        calls = [item for item in (getattr(response, "output", None) or []) if getattr(item, "type", "") == "function_call"]
        if not calls:
            raise PickError("no_call")
        if len(calls) > 1:
            raise PickError("multiple_calls")
        if getattr(calls[0], "name", "") != "pick":
            raise PickError("wrong_function")
        try:
            choice = json.loads(calls[0].arguments)["choice"]
        except (TypeError, ValueError, KeyError):
            raise PickError("bad_arguments") from None
        if not isinstance(choice, str):
            raise PickError("bad_arguments")
        return choice

    async def health_check(self) -> bool:
        """
        Check that OpenAI can serve a completion, at most one real call per window (VOTEBOT-51).

        Readiness here means chat can be served: the check still asks the model for a minimal completion, so a key
        without generation rights or an exhausted quota fails it, which a model lookup would not catch. What
        changed is the cost: the outcome is kept for `HEALTH_OK_TTL` seconds (a failure for `HEALTH_FAIL_TTL`, so a
        recovery is seen soon), and checks that arrive together share one call, so polling `/health/ready` makes at
        most one call a minute however often it is polled.

        Returns:
            True if the API is healthy, raises exception otherwise
        """
        async with self._health_lock:
            cached = self._health
            if cached is not None:
                age = time.monotonic() - cached[0]
                if age < (HEALTH_FAIL_TTL if cached[1] is not None else HEALTH_OK_TTL):
                    if cached[1] is not None:
                        raise cached[1]
                    return True
            try:
                # Make a minimal API call to verify the service can generate
                await self.client.responses.create(
                    model=self.model,
                    input="ping",
                    max_output_tokens=16,  # Minimum allowed by the API
                )
            except Exception as e:
                self._health = (time.monotonic(), e)
                logger.error("OpenAI health check failed", error=str(e))
                raise
            self._health = (time.monotonic(), None)
            return True


class LLMServiceFactory:
    """Factory for creating LLM service instances."""

    _instance: LLMService | None = None

    @classmethod
    def get_instance(cls, settings: Settings | None = None) -> LLMService:
        """Get or create a singleton LLM service instance."""
        if cls._instance is None:
            cls._instance = LLMService(settings)
        return cls._instance

    @classmethod
    def reset(cls) -> None:
        """Reset the singleton instance (useful for testing)."""
        cls._instance = None
