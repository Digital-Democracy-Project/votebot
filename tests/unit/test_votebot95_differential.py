"""VOTEBOT-95 (step C): where no bill is named, or no matched bill is carried, the streaming chat is what it was.

The golden `streaming_golden/step_c_main.json` was recorded by `record()` (below) on origin/main at fd73c0b3, BEFORE step C
existed: for each sample message the exact arguments the agent hands the model service, every chunk it yields, every
call it makes to the bill service (session and identifier) and to retrieval. The same run on the current code must be
equal. The current year is written as YEAR (the old clock-year guess is part of what is recorded).

VOTEBOT-114 changed two entries by hand (the bill-page "Who is the sponsor?" samples, 5 and 11): only their bill_service_calls
are different now, one read of the page bill, because a bill page always fetches. Every other entry is as recorded.

Re-record only from code that predates step C:  python tests/unit/test_votebot95_differential.py --record
"""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from votebot.api.schemas.chat import PageContext
from votebot.config import Settings
from votebot.core.agent import VoteBotAgent
from votebot.core.retrieval import RetrievalResult
from votebot.services.bill_votes import BillInfoResult
from votebot.services.llm import StreamChunk

GOLDEN = Path(__file__).parent / "streaming_golden" / "step_c_main.json"

SAMPLES = [
    ("How do I get involved?", PageContext(type="general")),
    ("What is a filibuster?", PageContext(type="general", jurisdiction="FL")),
    ("What is the latest action on AB 12 in Nevada?", PageContext(type="general")),
    ("Who voted for HB 1?", PageContext(type="general")),
    ("What happened to HB 1 in Florida?", PageContext(type="general", jurisdiction="FL", session="2026")),
    ("Who is the sponsor?", PageContext(type="bill", id="HB 1", jurisdiction="FL", session="2026")),
    ("What bills has she sponsored?", PageContext(type="legislator", id="ocd-person/1", title="Jane Doe", jurisdiction="FL")),
]
# the same messages on the canonical-id index (the production setting), where retrieval may carry matched bills
OCD_SAMPLES = [
    ("How do I get involved?", PageContext(type="general")),
    ("What is the latest action on AB 12 in Nevada?", PageContext(type="general")),
    ("Who voted for HB 1?", PageContext(type="general", jurisdiction="FL")),
    ("What happened to HB 1?", PageContext(type="general", jurisdiction="FL", session="2025")),
    ("Who is the sponsor?", PageContext(type="bill", id="HB 1", jurisdiction="FL", session="2025", ocd_bill_id="ocd-bill/1")),
]


def _jsonable(value):
    return json.loads(json.dumps(value, default=repr))


async def _record_agent(message: str, page: PageContext, ocd: bool = False) -> dict:
    settings = Settings(
        pinecone_index_name="ddp-knowledge-base", **({"bill_filter_key": "ocd_bill_id"} if ocd else {}), _env_file=None
    )
    agent = VoteBotAgent.__new__(VoteBotAgent)
    agent.settings = settings
    chunk = SimpleNamespace(id="c1", content="Some retrieved text.", metadata={"title": "T"}, score=0.9)
    retrieve = AsyncMock(return_value=RetrievalResult(chunks=[chunk], query_used="q", filters_applied={}, total_retrieved=1))
    agent.retrieval = SimpleNamespace(retrieve=retrieve)
    seen: list[dict] = []
    bill_calls: list[dict] = []

    async def stream(**kwargs):
        seen.append(_jsonable({k: v for k, v in kwargs.items() if k != "bill_tool"} | {"keys": sorted(kwargs)}))
        yield StreamChunk(text="It ")
        yield StreamChunk(text="passed.", done=True)

    async def get_bill_info(jurisdiction, session, bill_identifier):
        bill_calls.append({"jurisdiction": jurisdiction, "session": session, "bill_identifier": bill_identifier})
        return BillInfoResult(bill_id="b", bill_identifier=bill_identifier, jurisdiction=jurisdiction.upper(), title="T",
                              description=None, session=session, status=None, chamber=None, sponsors=[], actions=[],
                              votes=[], found=False)

    agent.llm = SimpleNamespace(stream=stream)
    agent.bill_votes = SimpleNamespace(settings=settings, get_bill_info=get_bill_info)
    agent._prefetch_legislator_info = AsyncMock(return_value="")
    agent._legislator_context_from_api_v3 = AsyncMock(return_value="")
    agent._live_states = AsyncMock(return_value=["FL", "NV"])
    agent._wants_bill_broker_data = lambda page: False
    agent._wants_legislator_scorecard = lambda page: False
    agent._log_query = lambda **kwargs: None
    events = [
        {"text": c.text, "done": c.done}
        async for c in agent.process_message_stream(message=message, session_id="s", page_context=page)
    ]
    return {
        "llm_call": seen,
        "events": events,
        "bill_service_calls": bill_calls,
        "retrieve_calls": _jsonable([{"query": c.kwargs.get("query"), "page": vars(c.kwargs.get("page_context"))} for c in retrieve.call_args_list]),
    }


def record() -> list[dict]:
    async def run():
        return [await _record_agent(m, p) for m, p in SAMPLES] + [await _record_agent(m, p, True) for m, p in OCD_SAMPLES]

    return json.loads(json.dumps(asyncio.run(run())).replace(str(datetime.now().year), "YEAR"))


class TestNoCarriedBillIsTodaysBehaviour:
    def test_the_golden_has_every_sample(self):
        assert len(json.loads(GOLDEN.read_text())) == len(SAMPLES) + len(OCD_SAMPLES)

    def test_current_code_equals_the_golden(self):
        assert record() == json.loads(GOLDEN.read_text())

    def test_no_bill_number_means_no_bill_service_call_and_one_retrieval(self):
        golden = json.loads(GOLDEN.read_text())
        for index in (0, 1, 6):
            assert golden[index]["bill_service_calls"] == []
            assert len(golden[index]["retrieve_calls"]) == 1


if __name__ == "__main__":
    if "--record" in sys.argv:
        GOLDEN.write_text(json.dumps(record(), indent=1, sort_keys=True) + "\n")
        print("recorded", GOLDEN)
