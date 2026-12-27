"""VOTEBOT-93: with `streaming_bill_tool_enabled` off the streaming chat is byte-for-byte what it was.

The golden file was recorded by running `record()` (below) on the code BEFORE this change (VOTEBOT-91's head, which is
this branch's parent): the exact keyword arguments the agent hands the model service, the exact request each model
client call carries, and every chunk / event that comes back, for a set of sample questions. This test records the same
thing from the current code, switch off, and requires the two to be equal. With the switch on, the only difference allowed
in the agent's call is the one data-rule line in the system prompt and the tool itself.

Re-record only from code that predates the switch:  python tests/unit/test_votebot93_switch_off_differential.py --record
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from tests.unit.streaming_fakes import FakeClient, completed, text
from votebot.api.schemas.chat import PageContext
from votebot.config import Settings
from votebot.core.agent import VoteBotAgent
from votebot.core.retrieval import RetrievalResult
from votebot.services.llm import LLMService, StreamChunk

GOLDEN = Path(__file__).parent / "streaming_golden" / "switch_off_main.json"

HISTORY = [{"role": "user", "content": "What is AB 12?"}, {"role": "assistant", "content": "It is a bill."}]
LLM_SAMPLES = [
    {"messages": [{"role": "user", "content": "Hi"}], "system_prompt": "You are VoteBot.", "enable_web_search": False},
    {"messages": [{"role": "user", "content": "Hi"}], "system_prompt": "You are VoteBot.", "enable_web_search": True},
    {"messages": [*HISTORY, {"role": "user", "content": "And its sponsor?"}], "system_prompt": "P", "enable_web_search": False},
    {"messages": [*HISTORY, {"role": "user", "content": "And its sponsor?"}], "system_prompt": "P", "enable_web_search": True},
    {"messages": [{"role": "user", "content": "x"}], "system_prompt": None, "enable_web_search": True},
    {"messages": [{"role": "user", "content": "x"}], "system_prompt": "P", "enable_web_search": False,
     "max_tokens": 77, "temperature": 0.3},
]
AGENT_SAMPLES = [
    ("Who voted for HB 1?", PageContext(type="general")),
    ("What is the status of AB 12 in Nevada?", PageContext(type="general")),
    ("Summarize this bill", PageContext(type="bill", id="HB 1", jurisdiction="FL", session="2026")),
    ("Who is the sponsor?", PageContext(type="bill", id="HB 1", jurisdiction="FL", session="2026")),
    ("What bills has she sponsored?", PageContext(type="legislator", id="ocd-person/1", title="Jane Doe", jurisdiction="FL")),
    ("How do I get involved?", PageContext(type="general")),
]


def _jsonable(value):
    return json.loads(json.dumps(value, default=repr))


async def _record_llm(sample: dict) -> dict:
    llm = LLMService(Settings(openai_api_key="x", _env_file=None))
    llm.client = FakeClient(scripts=[[text("Hel"), text("lo"), completed()]])
    kwargs = dict(sample)
    # `usage` (VOTEBOT-125) is a new field on the done chunk; the golden was recorded before it, and what it compares is unchanged
    chunks = [{k: v for k, v in vars(c).items() if k != "usage"} async for c in llm.stream(**kwargs)]
    return {"calls": _jsonable(llm.client.calls), "chunks": _jsonable(chunks)}


async def _record_agent(message: str, page: PageContext, settings: Settings) -> dict:
    agent = VoteBotAgent.__new__(VoteBotAgent)
    agent.settings = settings
    chunk = SimpleNamespace(id="c1", content="Some retrieved text.", metadata={"title": "T"}, score=0.9)
    agent.retrieval = SimpleNamespace(retrieve=AsyncMock(return_value=RetrievalResult(
        chunks=[chunk], query_used="q", filters_applied={}, total_retrieved=1)))
    seen: list[dict] = []

    async def stream(**kwargs):
        seen.append(_jsonable({k: v for k, v in kwargs.items() if k != "bill_tool"} | {"keys": sorted(kwargs)}))
        yield StreamChunk(text="It ")
        yield StreamChunk(text="passed.", done=True)

    agent.llm = SimpleNamespace(stream=stream)
    agent._should_use_bill_votes_tool = lambda *a, **k: True
    agent._prefetch_bill_info = AsyncMock(return_value="## Bill Information\nHB 1 passed")
    agent._prefetch_legislator_info = AsyncMock(return_value="")
    agent._legislator_context_from_api_v3 = AsyncMock(return_value="")
    agent._live_states = AsyncMock(return_value=["FL", "NV"])
    agent._log_query = lambda **kwargs: None
    agent.bill_votes = SimpleNamespace(settings=settings)
    events = [
        {"text": c.text, "done": c.done}
        async for c in agent.process_message_stream(message=message, session_id="s", page_context=page)
    ]
    return {"llm_call": seen, "events": events}


def record(settings: Settings | None = None) -> dict:
    async def run():
        settings_ = settings or Settings(pinecone_index_name="ddp-knowledge-base", _env_file=None)
        return {
            "llm": [await _record_llm(s) for s in LLM_SAMPLES],
            "agent": [await _record_agent(m, p, settings_) for m, p in AGENT_SAMPLES],
        }

    return asyncio.run(run())


class TestSwitchOffIsTodaysBehaviour:
    def test_the_golden_was_recorded_before_the_switch_existed(self):
        golden = json.loads(GOLDEN.read_text())
        assert len(golden["llm"]) == len(LLM_SAMPLES) and len(golden["agent"]) == len(AGENT_SAMPLES)
        assert all("bill_tool" not in c["llm_call"][0]["keys"] for c in golden["agent"])

    def test_default_settings_equal_the_golden(self):
        assert record() == json.loads(GOLDEN.read_text())

    def test_the_switch_set_to_false_equals_the_golden(self):
        settings = Settings(pinecone_index_name="ddp-knowledge-base", streaming_bill_tool_enabled=False, _env_file=None)
        assert record(settings) == json.loads(GOLDEN.read_text())

    def test_the_default_is_off(self):
        assert Settings(_env_file=None).streaming_bill_tool_enabled is False

    def test_only_the_production_defaults_file_turns_it_on(self):
        lines = (Path(__file__).parents[2] / "infrastructure/docker/prod.env.defaults").read_text().splitlines()
        assert [ln for ln in lines if ln.startswith("STREAMING_BILL_TOOL_ENABLED")] == ["STREAMING_BILL_TOOL_ENABLED=true"]

    def test_with_the_switch_on_only_the_tool_and_one_prompt_line_differ(self):
        from votebot.services.bill_tool import BILL_TOOL_DATA_RULE

        golden = json.loads(GOLDEN.read_text())
        on = Settings(pinecone_index_name="ddp-knowledge-base", streaming_bill_tool_enabled=True, _env_file=None)
        for before, after in zip(golden["agent"], record(on)["agent"], strict=True):
            (b,), (a,) = before["llm_call"], after["llm_call"]
            assert a["keys"] == sorted([*b["keys"], "bill_tool"])
            assert a["system_prompt"] == f"{b['system_prompt']}\n\n{BILL_TOOL_DATA_RULE}"
            assert {k: v for k, v in a.items() if k not in ("keys", "system_prompt")} == {
                k: v for k, v in b.items() if k not in ("keys", "system_prompt")}
            assert after["events"] == before["events"]


if __name__ == "__main__":
    if "--record" in sys.argv:
        GOLDEN.write_text(json.dumps(record(), indent=1, sort_keys=True) + "\n")
        print("recorded", GOLDEN)
