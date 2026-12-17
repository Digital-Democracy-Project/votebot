"""VOTEBOT-119: the `related_status_lookup` and `answer_usage` log lines (observability only). No network: fakes."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import patch

import httpx
import pytest

from tests.unit.streaming_fakes import FakeClient, completed, text
from votebot.config import Settings
from votebot.services import bill_votes
from votebot.services import llm as llm_module
from votebot.services.bill_votes import BillVotesService
from votebot.services.llm import LLMService


class Capture:
    def __init__(self):
        self.lines: list[tuple[str, dict]] = []

    def info(self, event, **kw):
        self.lines.append((event, kw))

    def warning(self, event, **kw):
        pass

    def error(self, event, **kw):
        pass

    def debug(self, event, **kw):
        pass

    def of(self, event):
        return [kw for e, kw in self.lines if e == event]


@pytest.fixture
def cap():
    c = Capture()
    with patch.object(llm_module, "logger", c), patch.object(bill_votes, "logger", c):
        yield c


# ---------- related_status_lookup ----------

RELATED = [
    {"identifier": "HB 1", "legislative_session": "2026"},
    {"identifier": "HB 2", "legislative_session": "2026"},
    {"identifier": "SB 9", "legislative_session": "2025"},
]


class FakeHttp:
    def __init__(self, behaviour):
        self.behaviour = behaviour

    async def get(self, url, **kw):
        return await self.behaviour(kw)


def _resp(code, body=None, bad_json=False):
    r = SimpleNamespace(status_code=code)

    def j():
        if bad_json:
            raise ValueError("SECRET bill text")
        return body

    r.json = j
    return r


def _run(behaviour, related=RELATED):
    svc = BillVotesService(
        Settings(
            openai_api_key="x",
            ddp_openstates_api_root="https://api.test/v3",
            ddp_openstates_bearer_token="t",
            _env_file=None,
        )
    )
    return asyncio.run(svc._with_related_status(FakeHttp(behaviour), "wa", related))


def test_lookup_line_counts_and_no_failure(cap):
    async def ok(kw):
        ids = [v for k, v in kw["params"] if k == "identifier"]
        return _resp(200, {"results": [{"identifier": ids[0], "latest_action_description": "Passed"}]})

    out = _run(ok)
    (line,) = cap.of("related_status_lookup")
    assert line["related_bills"] == 3 and line["groups"] == 2
    assert line["with_status"] == sum(1 for r in out if r.get("status")) == 2
    assert line["failure"] is None and isinstance(line["seconds"], float)


@pytest.mark.parametrize(
    "name,kind",
    [("http503", "http_5xx"), ("http429", "http_4xx"), ("parse", "parse"), ("timeout", "timeout"), ("other", "other")],
)
def test_lookup_line_failure_kind_is_short_enum_without_text(cap, name, kind):
    async def behaviour(kw):
        if name == "http503":
            return _resp(503)
        if name == "http429":
            return _resp(429)
        if name == "parse":
            return _resp(200, bad_json=True)
        if name == "timeout":
            raise httpx.ReadTimeout("SECRET bill text")
        raise RuntimeError("SECRET bill text")

    _run(behaviour)
    (line,) = cap.of("related_status_lookup")
    assert line["failure"] == kind
    assert line["with_status"] == 0
    assert "SECRET" not in repr(line)


def test_lookup_line_whole_lookup_timeout(cap):
    async def slow(kw):
        await asyncio.sleep(5)

    with patch.object(bill_votes, "RELATED_STATUS_TIMEOUT", 0.05):
        _run(slow)
    (line,) = cap.of("related_status_lookup")
    assert line["failure"] == "timeout"


def test_no_related_bills_still_writes_one_line_and_makes_no_call(cap):
    async def never(kw):
        raise AssertionError("no request for an empty list")

    assert _run(never, related=[]) == []
    (line,) = cap.of("related_status_lookup")
    assert (line["related_bills"], line["groups"], line["with_status"], line["failure"]) == (0, 0, 0, None)


# ---------- answer_usage ----------


def _llm(client, tool=False):
    llm = LLMService(Settings(openai_api_key="x", streaming_bill_tool_enabled=tool, _env_file=None))
    llm.client = client
    return llm


async def _collect(llm, **kw):
    return [c async for c in llm.stream(messages=[{"role": "user", "content": "hi"}], **kw)]


def _usage(i, o):
    return SimpleNamespace(input_tokens=i, output_tokens=o)


def _completed_with(usage, response_id="r", calls=None):
    ev = completed(response_id, calls)
    ev.response.usage = usage
    return ev


class ChatClient(FakeClient):
    """Chat Completions fake that, like the real API, sends usage in a last chunk with no choices, only when asked."""

    def __init__(self, usage=None, **kw):
        super().__init__(**kw)
        self.usage = usage

        async def create(**kwargs):
            self.calls.append(("chat.completions.create", kwargs))

            async def chunks():
                for piece in self.chat_pieces:
                    yield SimpleNamespace(
                        choices=[SimpleNamespace(delta=SimpleNamespace(content=piece), finish_reason=None)], usage=None
                    )
                yield SimpleNamespace(
                    choices=[SimpleNamespace(delta=SimpleNamespace(content=None), finish_reason="stop")], usage=None
                )
                if kwargs.get("stream_options") == {"include_usage": True} and self.usage:
                    yield SimpleNamespace(choices=[], usage=self.usage)

            return chunks()

        self.chat = SimpleNamespace(completions=SimpleNamespace(create=create))


def test_chat_completions_logs_usage_and_request_differs_only_by_stream_options(cap):
    client = ChatClient(usage=SimpleNamespace(prompt_tokens=120, completion_tokens=30, total_tokens=150))
    llm = _llm(client)
    chunks = asyncio.run(_collect(llm))
    assert "".join(c.text for c in chunks) == "Hello there." and chunks[-1].done
    (line,) = cap.of("answer_usage")
    assert line == {"path": "chat_completions", "input_tokens": 120, "output_tokens": 30, "model_rounds": 1}
    sent = dict(client.calls[0][1])
    assert sent.pop("stream_options") == {"include_usage": True}
    assert sent == {
        "model": llm.model,
        "messages": [{"role": "user", "content": "hi"}],
        "max_tokens": llm.max_tokens,
        "temperature": llm.temperature,
        "stream": True,
    }


def test_chat_completions_without_usage_says_not_available(cap):
    chunks = asyncio.run(_collect(_llm(ChatClient(usage=None))))
    assert "".join(c.text for c in chunks) == "Hello there." and chunks[-1].done
    (line,) = cap.of("answer_usage")
    assert line["usage"] == "usage not available" and "input_tokens" not in line


def test_responses_path_logs_usage(cap):
    client = FakeClient(scripts=[[text("A"), text("B"), _completed_with(_usage(50, 7))]])
    chunks = asyncio.run(_collect(_llm(client), enable_web_search=True))
    assert "".join(c.text for c in chunks) == "AB"
    (line,) = cap.of("answer_usage")
    assert line == {"path": "responses", "input_tokens": 50, "output_tokens": 7, "model_rounds": 1}
    assert "stream_options" not in client.calls[0][1]


def test_responses_path_without_usage(cap):
    client = FakeClient(scripts=[[text("A"), _completed_with(None)]])
    asyncio.run(_collect(_llm(client), enable_web_search=True))
    (line,) = cap.of("answer_usage")
    assert line["path"] == "responses" and line["usage"] == "usage not available"


class _Tool:
    async def run(self, arguments):
        return SimpleNamespace(text="record", ok=True)


def test_tool_loop_sums_usage_over_rounds(cap):
    call = [("c1", "get_bill", "{}")]
    client = FakeClient(
        scripts=[
            [_completed_with(_usage(100, 10), "r1", call)],
            [text("Answer."), _completed_with(_usage(200, 20), "r2")],
        ]
    )
    chunks = asyncio.run(_collect(_llm(client, tool=True), bill_tool=_Tool()))
    assert "".join(c.text for c in chunks) == "Answer."
    (line,) = cap.of("answer_usage")
    assert line == {"path": "tool_loop", "input_tokens": 300, "output_tokens": 30, "model_rounds": 2}


def test_tool_loop_one_round_no_usage(cap):
    client = FakeClient(scripts=[[text("Hi"), _completed_with(None)]])
    asyncio.run(_collect(_llm(client, tool=True), bill_tool=_Tool()))
    (line,) = cap.of("answer_usage")
    assert line == {"path": "tool_loop", "model_rounds": 1, "usage": "usage not available"}


def test_chat_stream_breaking_after_finish_reason_still_ends_with_done_and_one_line(cap):
    client = ChatClient(usage=None)

    async def create(**kwargs):
        async def chunks():
            yield SimpleNamespace(
                choices=[SimpleNamespace(delta=SimpleNamespace(content="Hi"), finish_reason=None)], usage=None
            )
            yield SimpleNamespace(
                choices=[SimpleNamespace(delta=SimpleNamespace(content=None), finish_reason="stop")], usage=None
            )
            raise RuntimeError("connection dropped before the usage chunk")

        return chunks()

    client.chat = SimpleNamespace(completions=SimpleNamespace(create=create))
    chunks = asyncio.run(_collect(_llm(client)))
    assert "".join(c.text for c in chunks) == "Hi" and chunks[-1].done
    (line,) = cap.of("answer_usage")
    assert line["usage"] == "usage not available"


def test_chat_stream_breaking_before_finish_reason_still_raises(cap):
    client = ChatClient(usage=None)

    async def create(**kwargs):
        async def chunks():
            yield SimpleNamespace(
                choices=[SimpleNamespace(delta=SimpleNamespace(content="Hi"), finish_reason=None)], usage=None
            )
            raise RuntimeError("dropped mid-answer")

        return chunks()

    client.chat = SimpleNamespace(completions=SimpleNamespace(create=create))
    with pytest.raises(RuntimeError):
        asyncio.run(_collect(_llm(client)))
