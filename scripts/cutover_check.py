#!/usr/bin/env python3
"""Read-only checks for the website cutover (SYNC-92): what `smoke_ws.py` does not cover.

`smoke_ws.py` proves the answers (the five-jurisdiction check). This script proves the wiring around
them, for the VoteBot that will serve the production site and, after a rollback, for the one that
serves it again. It sends no credential, writes nothing and changes nothing; every check is a GET or
one chat question. Give it the VoteBot's address only (never a key):

    python scripts/cutover_check.py --base https://<votebot-host> --origin https://<site-host> \\
        --ddp-url https://<site-host>/bill/<jurisdiction>/<session>/<bill id> \\
        --forbid-link <dev site host> --require-link-prefix https://<site-host>/ \\
        --csp https://<site-host>/ wss://<votebot-host> --page-not https://<site-host>/ <text>

What each option adds (a check runs only when its option is given; at least one is needed):
  * always with --base: `/votebot/v1/health/ready` answers 200 and `healthy` (not `degraded`)
  * --origin: `/votebot/v1/features` called with that Origin answers it back in
    `access-control-allow-origin`, and an address that is not allowed (--refused-origin) does not get it
  * --ddp-url: one chat question over `/ws/chat` on the bill that address names (resolved the way the
    widget does); the answer arrives, and
      --forbid-link TEXT (repeatable): no link in the answer or its citations contains TEXT
      --require-link-prefix URL: at least one link starts with URL (run up to --attempts times: the model
      links our own page only some of the time)
  * --csp PAGE ORIGIN (repeatable): the page's Content-Security-Policy `connect-src` lists ORIGIN (the enforced
    header, else the report-only one the site sends today). The site builds that list from the same
    `VOTEBOT_WS_URL` the chat uses, so this shows which VoteBot the site was built for; it is not a browser
    test (the rehearsal's browser step is)
  * --csp-not PAGE ORIGIN: the same list does NOT contain ORIGIN (the other VoteBot)
  * --page PAGE TEXT / --page-not PAGE TEXT: the page answers 200 and does / does not contain TEXT

Exit status is 0 only if every check that ran passed. Prints PASS or FAIL for each.
"""

from __future__ import annotations

import argparse
import asyncio
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from smoke_ws import (  # noqa: E402  (the one websocket client; do not write another)
    Result,
    ask,
    resolve_page_context,
)

LINK_RE = re.compile(r"https?://[^\s)\]>\"'<]+")
QUESTION = "What does this bill do, and where can I read it on the Digital Democracy Project site?"


def ws_url(base: str) -> str:
    parts = urlsplit(base.rstrip("/"))
    scheme = "wss" if parts.scheme == "https" else "ws"
    return urlunsplit((scheme, parts.netloc, "/ws/chat", "", ""))


def links_in(answer: str, citations: list[dict]) -> list[str]:
    found = [m.rstrip(".,;") for m in LINK_RE.findall(answer)]
    found += [str(c["url"]) for c in citations if c.get("url")]
    return found


def judge_links(links: list[str], forbid: list[str], require_prefix: str | None) -> list[str]:
    problems = [f"link {link} contains {bad!r}" for link in links for bad in forbid if bad.lower() in link.lower()]
    if require_prefix and not any(link.startswith(require_prefix) for link in links):
        problems.append(f"no link starts with {require_prefix} ({len(links)} link(s) seen)")
    return problems


def connect_src(headers: httpx.Headers) -> list[str] | None:
    policy = headers.get("content-security-policy") or headers.get("content-security-policy-report-only")
    if policy is None:
        return None
    for directive in policy.split(";"):
        words = directive.split()
        if words and words[0] == "connect-src":
            return words[1:]
    return []


def check_ready(client: httpx.Client, http_base: str) -> Result:
    r = Result("VoteBot ready")
    response = client.get(f"{http_base}/health/ready")
    status = response.json().get("status") if response.headers.get("content-type", "").startswith("application/json") else None
    if response.status_code != 200 or status != "healthy":
        r.problems.append(f"HTTP {response.status_code}, status {status!r}: {response.text[:300]}")
    return r


def check_origin(client: httpx.Client, http_base: str, origin: str, refused: str) -> list[Result]:
    allowed = Result(f"origin allowed: {origin}")
    got = client.get(f"{http_base}/features", headers={"Origin": origin}).headers.get("access-control-allow-origin")
    if got != origin:
        allowed.problems.append(f"access-control-allow-origin is {got!r}, expected {origin!r}: not in ALLOWED_ORIGINS?")
    no = Result(f"origin refused: {refused}")
    got = client.get(f"{http_base}/features", headers={"Origin": refused}).headers.get("access-control-allow-origin")
    if got in (refused, "*"):
        no.problems.append(f"access-control-allow-origin is {got!r} for an address that must not be allowed")
    return [allowed, no]


def check_csp(client: httpx.Client, page: str, origin: str, present: bool) -> Result:
    r = Result(f"{page} connect-src {'lists' if present else 'does not list'} {origin}")
    response = client.get(page)
    sources = connect_src(response.headers)
    if sources is None:
        r.problems.append(f"HTTP {response.status_code}: the page sends no Content-Security-Policy header")
    elif (origin in sources) != present:
        r.problems.append(f"connect-src is {' '.join(sources) or '(empty)'}")
    return r


def check_page(client: httpx.Client, page: str, text: str, present: bool) -> Result:
    r = Result(f"{page} {'contains' if present else 'does not contain'} {text!r}")
    response = client.get(page)
    if response.status_code != 200:
        r.problems.append(f"HTTP {response.status_code}")
    elif (text in response.text) != present:
        r.problems.append("text " + ("missing" if present else "present"))
    return r


async def check_answer_links(args: argparse.Namespace) -> Result:
    r = Result(f"answer for {args.ddp_url}")
    page_context = await resolve_page_context(args.base.rstrip("/"), args.ddp_url)
    attempts = max(1, args.attempts) if args.require_link_prefix else 1
    for attempt in range(1, attempts + 1):
        turn = await ask(ws_url(args.base), f"cutover-check-{attempt}", QUESTION, page_context, args.timeout)
        if turn.error or not turn.answer.strip():
            r.problems.append(f"error frame {turn.error}" if turn.error else "empty answer")
            return r
        links = links_in(turn.answer, turn.citations)
        problems = judge_links(links, args.forbid_link, args.require_link_prefix)
        r.notes.append(f"attempt {attempt}: {len(links)} link(s)")
        # a forbidden link is a failure at once; a missing own-page link is retried
        if not problems or any("contains" in p for p in problems) or attempt == attempts:
            r.problems += problems
            return r
    return r


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--base", required=True, help="the VoteBot's address, https://<host> (no path, no credential)")
    parser.add_argument("--origin", help="a site address that must be in ALLOWED_ORIGINS")
    parser.add_argument("--refused-origin", default="https://cutover-check.invalid", help="an address that must be refused")
    parser.add_argument("--ddp-url", help="a bill page address; one chat question is asked about it")
    parser.add_argument("--forbid-link", action="append", default=[], metavar="TEXT")
    parser.add_argument("--require-link-prefix", metavar="URL")
    parser.add_argument("--attempts", type=int, default=3, help="questions tried for --require-link-prefix. Default 3")
    parser.add_argument("--csp", nargs=2, action="append", default=[], metavar=("PAGE", "ORIGIN"))
    parser.add_argument("--csp-not", nargs=2, action="append", default=[], metavar=("PAGE", "ORIGIN"))
    parser.add_argument("--page", nargs=2, action="append", default=[], metavar=("PAGE", "TEXT"))
    parser.add_argument("--page-not", nargs=2, action="append", default=[], metavar=("PAGE", "TEXT"))
    parser.add_argument("--timeout", type=float, default=90.0, help="seconds to wait for each answer frame or page")
    return parser.parse_args(argv)


def guarded(name: str, call) -> list[Result]:
    """A refused connection or a timeout is a failed check, not a crash."""
    try:
        out = call()
        return out if isinstance(out, list) else [out]
    except Exception as e:  # noqa: BLE001
        return [Result(name, [f"{type(e).__name__}: {e}"])]


async def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    http_base = args.base.rstrip("/") + "/votebot/v1"
    print(f"target {args.base}\n")
    results: list[Result] = []
    with httpx.Client(timeout=args.timeout) as client:
        results += guarded("VoteBot ready", lambda: check_ready(client, http_base))
        if args.origin:
            results += guarded("origin", lambda: check_origin(client, http_base, args.origin, args.refused_origin))
        for page, origin in args.csp:
            results += guarded(page, lambda p=page, o=origin: check_csp(client, p, o, True))
        for page, origin in args.csp_not:
            results += guarded(page, lambda p=page, o=origin: check_csp(client, p, o, False))
        for page, text in args.page:
            results += guarded(page, lambda p=page, t=text: check_page(client, p, t, True))
        for page, text in args.page_not:
            results += guarded(page, lambda p=page, t=text: check_page(client, p, t, False))
    if args.ddp_url:
        try:
            results.append(await check_answer_links(args))
        except Exception as e:  # noqa: BLE001
            results.append(Result(f"answer for {args.ddp_url}", [f"{type(e).__name__}: {e}"]))
    for r in results:
        print(f"{'PASS' if r.ok else 'FAIL'}  {r.name}")
        for line in r.notes:
            print(f"        {line}")
        for line in r.problems:
            print(f"      ! {line}")
    failed = [r for r in results if not r.ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
