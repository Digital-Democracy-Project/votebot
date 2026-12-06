"""VOTEBOT-31: /content/resolve answers a clear 4xx, not a 500, for a legislator or organization URL it cannot resolve.

On the new deployment (canonical-id index) there is no Webflow (`WEBFLOW_*` unset by design) and ddp-next has no
organization page, so the old path ended in `HTTPException(500, "Webflow collection not configured for organization")`
(prod agent, ops-handoff reply 43, section B). The legacy index keeps its Webflow path untouched. The callers
(ddp-next `voatz.ts`, the old widget) treat any non-OK answer as "start on a general page".
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from pydantic import SecretStr

from votebot.api.routes import content

CANONICAL = "ocd_bill_id"  # Settings.bill_filter_key on the canonical-id index (the new deployment)
LEGACY = "webflow_id"


def _settings(bill_filter_key: str, **collections):
    return SimpleNamespace(
        bill_filter_key=bill_filter_key,
        ddp_broker_api_root="https://broker.test",
        webflow_bills_collection_id=collections.get("bills", ""),
        webflow_legislators_collection_id=collections.get("legislators", ""),
        webflow_organizations_collection_id=collections.get("organizations", ""),
        webflow_votebot_api_key=SecretStr("k"),
    )


ORG_URL = "https://digitaldemocracyproject.org/member-organizations/acme-voters"
LEGISLATOR_URL = "https://digitaldemocracyproject.org/legislators/jane-doe"


class TestOnTheCanonicalIdIndex:
    @pytest.fixture(autouse=True)
    def new_deployment(self, monkeypatch):
        monkeypatch.setattr(content, "get_settings", lambda: _settings(CANONICAL))  # no Webflow collection at all
        self.webflow = AsyncMock()
        monkeypatch.setattr(content, "fetch_webflow_item_by_slug", self.webflow)

    @pytest.mark.parametrize("url,kind", [(ORG_URL, "Organization"), (LEGISLATOR_URL, "Legislator")])
    async def test_an_unresolvable_url_is_a_clear_client_error_not_a_500(self, url, kind):
        with pytest.raises(HTTPException) as err:
            await content.resolve_content(url=url)
        assert 400 <= err.value.status_code < 500
        assert err.value.status_code != 500
        assert f"{kind} pages are not resolved yet" in err.value.detail
        self.webflow.assert_not_called()  # Webflow is never asked on this index

    async def test_it_is_logged_at_info_not_as_an_error(self, monkeypatch):
        logged = []
        monkeypatch.setattr(content, "logger", SimpleNamespace(
            info=lambda *a, **k: logged.append(("info", a, k)),
            error=lambda *a, **k: logged.append(("error", a, k)),
            warning=lambda *a, **k: logged.append(("warning", a, k)),
        ))
        with pytest.raises(HTTPException):
            await content.resolve_content(url=ORG_URL)
        assert [level for level, *_ in logged] == ["info"]
        assert "not resolved" in logged[0][1][0]  # the one line says why; nothing logged as an error

    async def test_a_url_nobody_recognises_is_still_a_400_with_the_expected_formats(self):
        with pytest.raises(HTTPException) as err:
            await content.resolve_content(url="https://digitaldemocracyproject.org/about")
        assert err.value.status_code == 400
        assert "Expected format" in err.value.detail

    async def test_a_ddp_next_bill_url_still_goes_through_the_broker(self, monkeypatch):
        resolver = AsyncMock(return_value={"type": "bill"})
        monkeypatch.setattr(content, "resolve_ddp_next_bill", resolver)
        out = await content.resolve_content(url="https://digitaldemocracyproject.org/bill/FL/2026/HB%20219")
        assert out == {"type": "bill"}
        resolver.assert_awaited_once()


class TestTheLegacyIndexIsUnchanged:
    """With a Webflow collection configured the path is exactly as before: the CMS is asked, a miss is a 404."""

    async def test_an_organization_is_looked_up_in_the_cms(self, monkeypatch):
        monkeypatch.setattr(content, "get_settings", lambda: _settings(LEGACY, organizations="orgs-collection"))
        webflow = AsyncMock(return_value={"id": "w1", "fieldData": {"name": "Acme Voters", "type-2": "Nonprofit"}})
        monkeypatch.setattr(content, "fetch_webflow_item_by_slug", webflow)
        out = await content.resolve_content(url=ORG_URL)
        assert (out["type"], out["id"], out["title"], out["webflow_id"]) == ("organization", "acme-voters", "Acme Voters", "w1")
        assert webflow.await_args.kwargs["collection_id"] == "orgs-collection"

    async def test_a_cms_miss_is_still_a_404(self, monkeypatch):
        monkeypatch.setattr(content, "get_settings", lambda: _settings(LEGACY, legislators="legislators-collection"))
        monkeypatch.setattr(content, "fetch_webflow_item_by_slug", AsyncMock(return_value=None))
        with pytest.raises(HTTPException) as err:
            await content.resolve_content(url=LEGISLATOR_URL)
        assert err.value.status_code == 404
        assert err.value.detail == "Content not found: jane-doe"

    async def test_a_legacy_index_with_no_collection_configured_is_still_the_500_that_shows_a_missing_setting(self, monkeypatch):
        """A misconfigured LEGACY deployment keeps its loud 500: only the canonical-id index (no Webflow by design) says 4xx."""
        monkeypatch.setattr(content, "get_settings", lambda: _settings(LEGACY))
        with pytest.raises(HTTPException) as err:
            await content.resolve_content(url=ORG_URL)
        assert err.value.status_code == 500
        assert "Webflow collection not configured for organization" in err.value.detail
