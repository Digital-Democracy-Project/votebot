"""VOTEBOT-95 gate: the shape of `/jurisdictions/<state>?include=legislative_sessions`.

Field names come from the data service's own response model (api-v3 `api/schemas.py`: `Jurisdiction`,
`LegislativeSession`) and the prod agent's read-only reply (top-level keys of a real answer). The values are
synthetic. No network: the client is a fake."""

from __future__ import annotations

from contextlib import asynccontextmanager

from votebot.config import Settings
from votebot.services.bill_votes import BillVotesService
from votebot.utils.bill_choice import BillCandidate, build_question

# top-level keys exactly as the prod agent reported for one state (None-valued keys are not sent)
JURISDICTION_BODY = {
    "id": "ocd-jurisdiction/country:us/state:xx/government",
    "name": "Example State",
    "classification": "state",
    "division_id": "ocd-division/country:us/state:xx",
    "url": "https://example.test",
    "latest_bill_update": "2026-12-14T10:00:00+00:00",
    "latest_people_update": "2026-12-01T10:00:00+00:00",
    "legislative_sessions": [
        {
            "identifier": "2026",
            "name": "2026 Regular Session",
            "classification": "primary",
            "start_date": "2026-01-14",
            "end_date": "2026-03-14",
            "is_current": False,
            "is_previous": True,
        },
        {
            "identifier": "2027",
            "name": "2027 Regular Session",
            "classification": "primary",
            "start_date": "2027-01-13",
            "end_date": "2027-03-13",
            "is_current": True,
            "is_previous": False,
        },
    ],
}


def _service(body):
    service = BillVotesService(Settings(ddp_openstates_api_root="http://api-v3.test"))
    seen = {}

    class Client:
        async def get(self, url, headers=None, params=None):
            seen["url"], seen["params"] = url, params
            return type("R", (), {"raise_for_status": lambda self: None, "json": lambda self: body})()

    @asynccontextmanager
    async def fake_client():
        yield Client()

    service._client = fake_client
    return service, seen


async def test_the_real_shape_gives_session_entries_and_a_named_question():
    service, seen = _service(JURISDICTION_BODY)
    entries = await service.get_jurisdiction_sessions("XX")
    assert seen["url"].endswith("/jurisdictions/xx") and ("include", "legislative_sessions") in seen["params"]
    assert [e["identifier"] for e in entries] == ["2026", "2027"]
    sessions = {e["identifier"]: e for e in entries}
    cands = [BillCandidate("a", "HJ 14", "XX", "2026", "T"), BillCandidate("b", "HJ 14", "XX", "2027", "T")]
    text, pending = build_question("XX", "HJ 14", cands, sessions)
    assert "2026 Regular Session" in text and "2027 Regular Session" in text
    assert pending["sessions"]["2027"] == {"name": "2027 Regular Session", "start_date": "2027-01-13", "end_date": "2027-03-13"}


async def test_a_body_without_the_sessions_key_is_an_empty_list():
    service, _ = _service({k: v for k, v in JURISDICTION_BODY.items() if k != "legislative_sessions"})
    assert await service.get_jurisdiction_sessions("XX") == []
