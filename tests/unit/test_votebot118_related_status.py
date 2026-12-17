"""VOTEBOT-118: each related bill's latest action sits in the bill record; the lookup never costs the record."""

import asyncio
import time

import httpx
import pytest

import votebot.services.bill_votes as bv
from votebot.config import Settings
from votebot.services.bill_votes import BillInfoResult, BillVotesService, render_bill_record

HB153_RELATED = [
    {"identifier": "SB 94", "legislative_session": "2026", "relation_type": "companion", "label": "Identical bill"},
    {"identifier": "HB 511", "legislative_session": "2026", "relation_type": "related", "label": None},
]


def payload(related):
    return {
        "id": "ocd-bill/1", "identifier": "HB 153", "title": "A bill", "session": "2026",
        "from_organization": {"classification": "lower"}, "openstates_url": "https://openstates.org/va/bills/2026/HB153/",
        "related_bills": related, "actions": [], "votes": [], "abstracts": [], "sponsorships": [], "sources": [],
    }


def listing(*rows):
    return {"results": [
        {"identifier": i, "latest_action_date": d, "latest_action_description": a} for i, d, a in rows
    ]}


def service(handler, monkeypatch, **kw):
    real = httpx.AsyncClient
    monkeypatch.setattr(bv.httpx, "AsyncClient", lambda **k: real(transport=httpx.MockTransport(handler), **k))
    return BillVotesService(Settings(
        _env_file=None, ddp_openstates_api_root="https://api.test/v3", ddp_openstates_bearer_token="t", **kw))


def route(related, list_handler):
    calls = []

    async def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.url.path.endswith("/bills"):
            return await list_handler(request)
        return httpx.Response(200, json=payload(related))

    return handler, calls


async def ok_list(request):
    return httpx.Response(200, json=listing(
        ("SB 94", "2026-03-20", "Acts of Assembly Chapter text (CHAP0568)"),
        ("HB 511", "2026-02-10", "Left in Rules"),
    ))


@pytest.mark.asyncio
async def test_hb153_record_prints_a_status_line_per_related_bill(monkeypatch):
    handler, calls = route(HB153_RELATED, ok_list)
    svc = service(handler, monkeypatch)
    info = await svc._fetch_bill_info("va", "2026", "HB153")
    text = svc.format_bill_info_document(info)
    assert "- SB 94 (2026, companion; Identical bill): Acts of Assembly Chapter text (CHAP0568), 2026-03-20" in text
    assert "- HB 511 (2026, related): Left in Rules, 2026-02-10" in text
    lst = [r for r in calls if r.url.path.endswith("/bills")]
    assert len(lst) == 1  # one session -> one call
    q = lst[0].url.params
    assert q["jurisdiction"] == "va" and q["session"] == "2026" and q.get_list("identifier") == ["SB 94", "HB 511"]


@pytest.mark.asyncio
async def test_a_failing_lookup_keeps_the_record_and_says_status_not_available(monkeypatch):
    async def boom(request):
        raise httpx.ConnectError("down")

    handler, _ = route(HB153_RELATED, boom)
    svc = service(handler, monkeypatch)
    info = await svc._fetch_bill_info("va", "2026", "HB153")
    assert info is not None and info.found
    text = svc.format_bill_info_document(info)
    assert "- SB 94 (2026, companion; Identical bill): status not available" in text
    assert "- HB 511 (2026, related): status not available" in text


@pytest.mark.asyncio
async def test_a_500_from_the_lookup_is_not_available_too(monkeypatch):
    async def err(request):
        return httpx.Response(500)

    handler, _ = route(HB153_RELATED, err)
    svc = service(handler, monkeypatch)
    info = await svc._fetch_bill_info("va", "2026", "HB153")
    assert "status not available" in svc.format_bill_info_document(info)


@pytest.mark.asyncio
async def test_a_stalled_lookup_is_cut_at_the_wall_clock_bound_and_the_record_survives(monkeypatch):
    monkeypatch.setattr(bv, "RELATED_STATUS_TIMEOUT", 0.2)

    async def stalled(request):
        await asyncio.sleep(5)
        return httpx.Response(200, json=listing(("SB 94", "d", "x")))

    handler, _ = route(HB153_RELATED, stalled)
    svc = service(handler, monkeypatch)
    t = time.monotonic()
    info = await svc._fetch_bill_info("va", "2026", "HB153")
    assert time.monotonic() - t < 1.0 and info is not None and info.found
    assert "- SB 94 (2026, companion; Identical bill): status not available" in svc.format_bill_info_document(info)


def test_the_bound_is_three_seconds():
    assert bv.RELATED_STATUS_TIMEOUT == 3.0


@pytest.mark.asyncio
async def test_an_odd_related_bill_shape_never_fails_the_record(monkeypatch):
    odd = [{"identifier": ["not", "a", "string"], "legislative_session": {"x": 1}}, "garbage", None]
    handler, _ = route(odd, ok_list)
    svc = service(handler, monkeypatch)
    info = await svc._fetch_bill_info("va", "2026", "HB153")
    assert info is not None and info.found and info.related_bills == odd


@pytest.mark.asyncio
async def test_sessions_are_looked_up_together_not_one_after_another(monkeypatch):
    related = [
        {"identifier": "SB 1", "legislative_session": "2025", "relation_type": "related"},
        {"identifier": "SB 2", "legislative_session": "2026", "relation_type": "related"},
    ]

    async def slow(request):
        await asyncio.sleep(0.3)
        s = request.url.params["session"]
        return httpx.Response(200, json=listing((f"SB {1 if s == '2025' else 2}", "2026-01-01", f"act {s}")))

    handler, calls = route(related, slow)
    svc = service(handler, monkeypatch)
    t = time.monotonic()
    info = await svc._fetch_bill_info("va", "2026", "HB153")
    assert time.monotonic() - t < 0.55  # two 0.3 s calls: the sum would be 0.6
    text = svc.format_bill_info_document(info)
    assert "SB 1 (2025, related): act 2025, 2026-01-01" in text and "SB 2 (2026, related): act 2026, 2026-01-01" in text
    assert len([r for r in calls if r.url.path.endswith("/bills")]) == 2


@pytest.mark.asyncio
async def test_21_related_bills_print_20_statuses_and_count_the_rest(monkeypatch):
    related = [{"identifier": f"SB {n}", "legislative_session": "2026", "relation_type": "related"} for n in range(1, 22)]

    async def lst(request):
        ids = request.url.params.get_list("identifier")
        return httpx.Response(200, json=listing(*[(i, "2026-01-01", "Passed") for i in ids]))

    handler, calls = route(related, lst)
    svc = service(handler, monkeypatch)
    info = await svc._fetch_bill_info("va", "2026", "HB153")
    asked = [r for r in calls if r.url.path.endswith("/bills")][0].url.params.get_list("identifier")
    assert len(asked) == 20 and "SB 21" not in asked
    text = svc.format_bill_info_document(info)
    assert text.count(": Passed, 2026-01-01") == 20
    assert "1 more related bills not shown" in text and "SB 21 (" not in text


def record(**kw):
    base = {"bill_id": "b", "bill_identifier": "HB 153", "jurisdiction": "VA", "title": "T", "description": None,
            "session": "2026", "status": "s", "chamber": "lower", "sponsors": [], "actions": [], "votes": []}
    return BillInfoResult(**{**base, **kw})


def test_pointer_clause_only_when_the_tool_is_on():
    res = record(related_bills=[{**HB153_RELATED[0], "status": {"date": "2026-03-20", "description": "Chaptered"}}])
    on, off = render_bill_record(res, 1000, tool_on=True), render_bill_record(res, 1000, tool_on=False)
    clause = "For a related bill's votes, actions or text, get_bill reads one."
    assert clause in on and clause not in off
    assert on.index("SB 94") < on.index(clause)  # after the related list


def test_no_related_bills_leaves_the_record_unchanged():
    res = record()
    text = render_bill_record(res, 1000, tool_on=False)
    assert "Related" not in text and "get_bill" not in text and "not available" not in text
    # tool on adds nothing either when there is no related list
    assert render_bill_record(res, 1000, tool_on=True) == text


@pytest.mark.asyncio
async def test_a_bill_with_no_related_bills_makes_no_extra_call(monkeypatch):
    handler, calls = route([], ok_list)
    svc = service(handler, monkeypatch)
    await svc._fetch_bill_info("va", "2026", "HB153")
    assert not [r for r in calls if r.url.path.endswith("/bills")]


def test_statuses_count_inside_the_logged_token_estimate(monkeypatch):
    logged = []
    monkeypatch.setattr(bv.logger, "info", lambda event, **kw: logged.append((event, kw)))
    bare = record(related_bills=list(HB153_RELATED))
    full = record(related_bills=[{**r, "status": {"date": "2026-03-20", "description": "A long latest action text " * 4}}
                                 for r in HB153_RELATED])
    render_bill_record(bare, 1000)
    render_bill_record(full, 1000)
    a, b = [kw for ev, kw in logged if ev == "bill_record_rendered"]
    assert set(a) == set(b) and b["record_chars"] > a["record_chars"]
