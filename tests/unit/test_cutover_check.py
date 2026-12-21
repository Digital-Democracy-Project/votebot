"""SYNC-92: scripts/cutover_check.py against local fakes only (a stdlib HTTP server and the real /ws/chat route with the
agent faked, as in test_smoke_ws). Nothing here touches a real service or needs a credential.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
import threading
from argparse import Namespace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import pytest

from tests.unit.test_smoke_ws import server  # noqa: F401  (the local /ws/chat server fixture)
from tests.unit.test_websocket_protocol import BILL, DEFAULT_CITATIONS, FakeAgent

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location("cutover_check", SCRIPTS / "cutover_check.py")
cc = importlib.util.module_from_spec(spec)
sys.modules["cutover_check"] = cc
spec.loader.exec_module(cc)

SITE = "https://site.test"
CHAT = "wss://chat-a.test"
OTHER_CHAT = "wss://chat-b.test"


class FakeWeb(BaseHTTPRequestHandler):
    ready = {"status": "healthy"}
    ready_code = 200
    allowed = [SITE]
    csp = f"default-src 'self'; connect-src 'self' {CHAT} https://chat-a.test"
    body = "<html>new page /_next/ </html>"

    def log_message(self, *a):  # keep the test output clean
        pass

    def _send(self, code, body, headers=None, ctype="application/json"):
        data = body.encode()
        self.send_response(code)
        self.send_header("content-type", ctype)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):  # noqa: N802
        origin = self.headers.get("Origin")
        if self.path == "/votebot/v1/health/ready":
            self._send(FakeWeb.ready_code, json.dumps(FakeWeb.ready))
        elif self.path == "/votebot/v1/features":
            cors = {"access-control-allow-origin": origin} if origin in FakeWeb.allowed else {}
            self._send(200, "{}", cors)
        elif self.path == "/page":
            headers = {"content-security-policy-report-only": FakeWeb.csp} if FakeWeb.csp else {}
            self._send(200, FakeWeb.body, headers, "text/html")
        else:
            self._send(404, "{}")


@pytest.fixture
def web():
    FakeWeb.ready, FakeWeb.ready_code, FakeWeb.allowed = {"status": "healthy"}, 200, [SITE]
    FakeWeb.csp, FakeWeb.body = f"default-src 'self'; connect-src 'self' {CHAT} https://chat-a.test", "<html>new page /_next/ </html>"
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), FakeWeb)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


def run(*argv) -> int:
    return asyncio.run(cc.main(["--timeout", "5", *argv]))


class TestPureLogic:
    def test_ws_url_follows_the_scheme(self):
        assert cc.ws_url("https://h.test/") == "wss://h.test/ws/chat"
        assert cc.ws_url("http://127.0.0.1:8000") == "ws://127.0.0.1:8000/ws/chat"

    def test_links_come_from_the_answer_and_the_citations(self):
        found = cc.links_in("See [HB 1](https://a.test/bill/x). More: https://b.test/y.", [{"url": "https://c.test/z"}, {}])
        assert found == ["https://a.test/bill/x", "https://b.test/y", "https://c.test/z"]

    def test_a_forbidden_text_fails_and_a_missing_prefix_fails(self):
        assert cc.judge_links(["https://dev.site.test/bill/x"], ["dev.site.test"], None)
        assert not cc.judge_links(["https://site.test/bill/x"], ["dev.site.test"], "https://site.test/")
        assert cc.judge_links(["https://other.test/x"], [], "https://site.test/")
        assert cc.judge_links([], [], "https://site.test/")

    def test_a_forbidden_host_is_found_whatever_its_case(self):
        assert cc.judge_links(["https://DEV.Site.test/x"], ["dev.site.test"], None)

    def test_connect_src_is_read_from_either_policy_header(self):
        h = httpx.Headers({"content-security-policy": "a b; connect-src 'self' wss://x.test"})
        assert cc.connect_src(h) == ["'self'", "wss://x.test"]
        assert cc.connect_src(httpx.Headers({})) is None
        assert cc.connect_src(httpx.Headers({"content-security-policy": "default-src 'self'"})) == []


class TestHttpChecks:
    def test_a_healthy_ready_passes(self, web, capsys):
        assert run("--base", web) == 0
        assert "PASS  VoteBot ready" in capsys.readouterr().out

    def test_a_degraded_ready_fails(self, web, capsys):
        FakeWeb.ready = {"status": "degraded"}
        assert run("--base", web) == 1
        assert "'degraded'" in capsys.readouterr().out

    def test_ready_503_fails(self, web):
        FakeWeb.ready_code = 503
        assert run("--base", web) == 1

    def test_an_allowed_origin_passes_and_the_refused_one_is_refused(self, web, capsys):
        assert run("--base", web, "--origin", SITE) == 0
        assert "PASS  origin refused" in capsys.readouterr().out

    def test_an_origin_missing_from_the_list_fails(self, web, capsys):
        FakeWeb.allowed = []
        assert run("--base", web, "--origin", SITE) == 1
        assert "ALLOWED_ORIGINS" in capsys.readouterr().out

    def test_a_server_that_allows_everything_fails_the_refusal_check(self, web, capsys):
        FakeWeb.allowed = type("Any", (), {"__contains__": lambda s, o: True})()
        assert run("--base", web, "--origin", SITE) == 1
        assert "FAIL  origin refused" in capsys.readouterr().out

    def test_csp_names_the_chat_the_site_was_built_with(self, web):
        page = f"{web}/page"
        assert run("--base", web, "--csp", page, CHAT, "--csp-not", page, OTHER_CHAT) == 0
        assert run("--base", web, "--csp", page, OTHER_CHAT) == 1
        assert run("--base", web, "--csp-not", page, CHAT) == 1

    def test_a_page_with_no_policy_fails_the_csp_check(self, web, capsys):
        FakeWeb.csp = ""
        assert run("--base", web, "--csp", f"{web}/page", CHAT) == 1
        assert "no Content-Security-Policy" in capsys.readouterr().out

    def test_page_text_present_and_absent(self, web):
        page = f"{web}/page"
        assert run("--base", web, "--page", page, "/_next/", "--page-not", page, "./dist/ddp-chat.min.js") == 0
        assert run("--base", web, "--page", page, "./dist/ddp-chat.min.js") == 1
        assert run("--base", web, "--page-not", page, "/_next/") == 1

    def test_a_missing_page_fails(self, web):
        assert run("--base", web, "--page", f"{web}/nope", "x") == 1

    def test_an_unreachable_target_fails_instead_of_crashing(self, capsys):
        assert run("--base", "http://127.0.0.1:9") == 1
        assert "FAIL" in capsys.readouterr().out


class TestAnswerLinks:
    @pytest.fixture
    def args(self, server, monkeypatch):  # noqa: F811
        async def resolved(base, url):
            return {"type": "bill", "id": "HB 1", "jurisdiction": "XX", "session": "1", "ocd_bill_id": BILL}

        monkeypatch.setattr(cc, "resolve_page_context", resolved)
        base = server.replace("ws://", "http://").removesuffix("/ws/chat")
        return Namespace(base=base, ddp_url="https://site.test/bill/x", forbid_link=[], require_link_prefix=None, attempts=3, timeout=5)

    def answer(self, *chunks):
        FakeAgent.responder = lambda message: (list(chunks), False)

    def test_an_answer_with_no_forbidden_link_passes(self, args):
        self.answer("Read it at https://site.test/bill/x today.")
        args.forbid_link = ["dev.site.test"]
        assert asyncio.run(cc.check_answer_links(args)).ok

    def test_a_dev_link_in_the_answer_fails(self, args):
        self.answer("Read it at https://dev.site.test/bill/x today.")
        args.forbid_link = ["dev.site.test"]
        r = asyncio.run(cc.check_answer_links(args))
        assert not r.ok and "dev.site.test" in r.problems[0]

    def test_a_dev_link_in_a_citation_fails(self, args, monkeypatch):
        FakeAgent.citations = [DEFAULT_CITATIONS[0].model_copy(update={"url": "https://dev.site.test/x"})]
        self.answer("No links here.")
        args.forbid_link = ["dev.site.test"]
        assert not asyncio.run(cc.check_answer_links(args)).ok

    def test_the_required_own_page_link_is_retried_then_fails(self, args):
        calls = []
        FakeAgent.responder = lambda message: (calls.append(1) or ["No link."], False)
        args.require_link_prefix = "https://site.test/"
        assert not asyncio.run(cc.check_answer_links(args)).ok
        assert len(calls) == 3

    def test_the_required_link_passes_when_a_later_attempt_has_it(self, args):
        answers = iter([["No link."], ["Here: https://site.test/bill/x"]])
        FakeAgent.responder = lambda message: (next(answers), False)
        args.require_link_prefix = "https://site.test/"
        assert asyncio.run(cc.check_answer_links(args)).ok

    def test_a_forbidden_link_is_not_retried(self, args):
        calls = []
        FakeAgent.responder = lambda message: (calls.append(1) or ["https://dev.site.test/x"], False)
        args.forbid_link, args.require_link_prefix = ["dev.site.test"], "https://site.test/"
        assert not asyncio.run(cc.check_answer_links(args)).ok
        assert len(calls) == 1

    def test_an_error_frame_fails(self, args):
        FakeAgent.fail = True
        assert not asyncio.run(cc.check_answer_links(args)).ok
