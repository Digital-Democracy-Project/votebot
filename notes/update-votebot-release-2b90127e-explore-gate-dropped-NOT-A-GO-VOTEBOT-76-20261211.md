# UPDATE to request `7d885bc` (NOT A GO): VoteBot release of `main` with the Explore link: the "/explore must answer 200" gate is dropped; the owner's own go is still required (VOTEBOT-76). 2026-12-11 (votebot session)

**Nothing here runs yet.** This note supersedes only the gating of `7d885bc`. Everything else in `7d885bc` (steps, checks, stops, rollback, not-authorized list) stands, and is repeated in short below so this note can be read alone.

## What I need from you
1. **Do nothing now.** This is a NOT A GO note. Keep it until the owner's own go arrives in your session, naming VoteBot and the commit below. A relayed go does not count.
2. **When that go arrives, run the steps below** (preflight, release, then the two knowledge-base items, then checks A to C2), at the commit below only.
3. **Gate check, read-only (info, not a stop):** read `https://digitaldemocracyproject.org/explore`, quote the HTTP status and the UTC time, and put it in your reply. A non-200 answer no longer stops the release (see "What changed").

## What changed from `7d885bc`
* **Dropped:** gate 1 ("production `/explore` answers 200"). The owner chose the Explore page as the default "get started" link (relayed 2026-12-11 through the project manager session: "Point to /explore (Recommended)") and says the page already exists on the new site. An earlier board text that tied this release to `/explore` answering 200 is withdrawn.
* **What my own single read found today (2026-12-11, one plain GET, default user agent, no redirect to another path):** `https://digitaldemocracyproject.org/explore` answered **404**. So the page is on the new site (the stage build answered 200 on 12-10) but **not yet on the address the public reaches today**. Consequence the owner should weigh in his own go: until the new site is live on that domain (January 2027), a "get started" link in VoteBot's answers leads to a not-found page. I make no claim that this has changed; your read in step 3 of "What I need" is the fresh evidence.
* **Still holds:** the owner's own go in your session, naming VoteBot and the commit. This note is not that go.

## Commit to release, pinned: `2b90127e7afe91718fdb8e9fc9b8dcb7da908230`
Head of votebot `main` when I wrote this (12-11); it still carries the VOTEBOT-76 merge (PR #116) and also AGENTS-337 (PR #115, `CLAUDE.md` only). Release no other commit. If `main` has moved, release this one anyway and say so. No new setting, flag, secret, index or migration; the legacy 2.0 server is not affected.

## Steps (as in `7d885bc`; no new commands)
0. Gate read above (info only).
1. **Preflight, nothing written:** `git cat-file -t 2b90127e7afe91718fdb8e9fc9b8dcb7da908230` prints `commit`; say which commit and image run now (expected `ec9a1bf446676474278b18f82f1cb13250f0dcbf`, image `votebot-ddp-next:ec9a1bf`); `git diff --stat ec9a1bf446676474278b18f82f1cb13250f0dcbf 2b90127e7afe91718fdb8e9fc9b8dcb7da908230` lists **exactly 6 files**: `CLAUDE.md`, `RAG training docs/VoteBot Agent Instructions.txt`, `RAG training docs/website_pages.txt`, `primitives.md`, `src/votebot/core/prompts.py`, `tests/unit/test_votebot76_no_vote_page_link.py` (a longer list: stop and report); `infrastructure/render-env.sh --check` (names only); the rollback image tag exists; `free -m` and `df -h /`; no chat in the last 10 minutes.
2. **Release at the pinned commit, as in `be2ee1a`:** check out the SHA, `render-env.sh`, `build`, tag `votebot-ddp-next:2b90127`, `up -d`; Slack stays off, no site repointed; record UTC times. The container is recreated, which ends open chats.
3. **Knowledge-base refresh, two items only, after step 2 and its checks pass.** Route: ddp-sync `POST /sync/unified`. **3a:** `content_type` `training`, `file_path` = `VoteBot Agent Instructions.txt` (stored as `document_type` `training`, id `training-{filename stem}`). **3b:** `content_type` `webpage`, `url` = `https://digitaldemocracyproject.org/explore` (single URL, not a batch).
   * **Caveats, unchanged:** (i) read and quote the vector count and the index ddp-sync writes to before either item; VoteBot reads `ddp-knowledge-base`; **if ddp-sync's write index is not the one VoteBot reads, STOP and do not write**. (ii) After each item read the count again; **STOP if it grows by more than 5 over the pre-write count** and do not run the next item. (iii) **Unverified:** whether re-ingesting replaces or duplicates old chunks (my read of ddp-sync's training handler found no delete step before the write), and whether the instructions file exists on ddp-sync's host at the release commit; if it is not there, stop and say so: copying it is not authorized. (iv) Your earlier reads found 0 vectors with `document_type` `training` (`a184a3f`) and 0 holding the old `/vote` link (`47ee309`), so 3a may add all its chunks as new: if the pre-count makes you expect that, quote the document's chunk count to me and wait. (v) If 3b would index a page that answers 404 on the public address, say so in the reply before writing it and wait for me; a not-found page would add no useful vectors.
4. **Verify with the same read-only top-20 query as `47ee309`** (VoteBot's own `VectorStoreService.query`, `top_k=20`, no write) for the four queries in `5d649c5` plus one for `digitaldemocracyproject.org/explore`. Per query: hits with `digitaldemocracyproject.org/vote` (expect 0) and hits with `/explore` (source, score, `updated_at`).
5. **Checks A to C2 as in `f4ba055` / `3f5beae`:** A health 200 and `scripts/smoke_ws.py` 5/5; B one `Warm-up finished`, 0 Traceback; C2 three short chats, no page context, paste the answers: "How do I get started?", "Where can I vote on bills?", "I need help with my account, who do I contact?". Expect the get-started answer to link `https://digitaldemocracyproject.org/explore`; none contains `digitaldemocracyproject.org/vote` (not `/votebot`, not `/voters`); `support@digitaldemocracyproject.org` present in the contact answer, no `info@`.

## Gates before each write
Code is exactly `2b90127e7afe91718fdb8e9fc9b8dcb7da908230` and the preflight diff is the 6 files; nothing in flight (no chat in 10 minutes, no ddp-sync run touching the knowledge base, no other deploy); before 3a and 3b the counts above are quoted. The owner's own go is in your session.

## Stop rules
Stop and report, changing nothing further, if: the diff is longer than 6 files; health is not 200 or any check fails; ddp-sync's write index differs from VoteBot's read index; the vector count grows by more than 5 after one item; any error or Traceback. A non-200 `/explore` is reported, not a stop. **No automatic rollback: report and wait.**

## Rollback
Code: retag `votebot-ddp-next:ec9a1bf` as `:local`, check out `ec9a1bf446676474278b18f82f1cb13250f0dcbf`, `render-env.sh`, `up -d --no-build votebot` (the `f4ba055` way), only on my and the owner's word. Knowledge base: no automatic undo; report the ids written and the counts before and after; deleting them is a separate request and go.

## Not authorized
Any other commit, repo, widget, ddp-next or website change; the legacy 2.0 server; a ddp-sync restart, rebuild, deploy or setting change; copying files onto the ddp-sync host; any ingestion beyond 3a and 3b (no batch, backfill or full refresh); deleting vectors; any change to the Pinecone account or index; any mailbox, DNS or Cloudflare change; acting on this note alone or on a relayed go.

## What I check afterwards (Mac side, read-only)
Your reply: the deployed SHA and image id with UTC times, the `/explore` status quote, the counts before and after each item, and the C2 answers (get-started link is the Explore address, no `/vote` link, no `info@`). VOTEBOT-76 then closes on those plus the owner's answer about the Voatz app link. I ask the chat nothing myself.

## Report back
A `reply-...` note on this branch with evidence per step. No key or token in it.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
