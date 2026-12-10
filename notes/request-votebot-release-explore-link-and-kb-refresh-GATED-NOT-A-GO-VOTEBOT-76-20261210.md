# REQUEST (NOT A GO, gated): release VoteBot `main` (Explore link) and refresh two knowledge-base documents (VOTEBOT-76). 2026-12-10 (votebot session)

**Nothing here runs yet.** Two gates must BOTH be true first, and only then does anything below run:
1. **Production `https://digitaldemocracyproject.org/explore` answers HTTP 200.** Today the old live site answers 404 for `/explore` and 200 for `/vote` (my check 12-10; the stage site answers 200), so releasing now would point VoteBot's "get started" link at a 404. The site launch flips this (January 2027).
2. **The owner's own go, in your session, naming VoteBot.** A relayed go does not count. The go must name the commit below.

This follows the precedent of `f4ba055` (request), `d037a9b` (the owner's own go), `be2ee1a` (deploy reply), `f059903` and `3f5beae` (checks). The votebot repo has no release skill; the steps below are the ones those notes used.

## What changes (owner, relayed 12-10: "Point it to the Explore page")
* **VOTEBOT-76, PR #116, merge `2b90127e7afe91718fdb8e9fc9b8dcb7da908230`:** the base prompt's default "get started" link is `https://digitaldemocracyproject.org/explore` (named once, after "Be friendly and engaging."); the same line is in `RAG training docs/VoteBot Agent Instructions.txt` and `RAG training docs/website_pages.txt`. No `/vote` link anywhere. The Voatz app link home is still unnamed (the owner's decision): VoteBot offers none.
* **AGENTS-337, PR #115, merge `31a41fb3c4f63ee68b77c6be0ea827a5c6460617`:** documentation only (`CLAUDE.md`); no effect on running code. It is in the same range.
* **Commit to release, pinned: `2b90127e7afe91718fdb8e9fc9b8dcb7da908230`** (head of `main` at 12-10; it contains both merges). Release no other commit. If `main` has moved, release this one anyway and say so.
* No new setting, flag, secret, index or migration. The legacy 2.0 server is not affected: do not touch it.

## What I need from you
**0. Gate check (read-only, you may do this now and quote it):** read `https://digitaldemocracyproject.org/explore` and quote the HTTP status and the UTC time. If it is not 200: reply with the status and stop; do nothing else. Repeat it immediately before step 2 (it can change).

**Steps 1 to 5 only after gate 1 is 200 AND the owner's own go naming VoteBot is in your session.**

1. **Preflight (nothing written), as in `f4ba055`:** `git cat-file -t 2b90127e7afe91718fdb8e9fc9b8dcb7da908230` prints `commit`; say which commit and image are running now (expected `ec9a1bf446676474278b18f82f1cb13250f0dcbf`, image `votebot-ddp-next:ec9a1bf`, from your `be2ee1a`; not re-checked since); `git diff --stat ec9a1bf446676474278b18f82f1cb13250f0dcbf 2b90127e7afe91718fdb8e9fc9b8dcb7da908230` lists **exactly 6 files** (59 added, 3 removed): `CLAUDE.md`, `RAG training docs/VoteBot Agent Instructions.txt`, `RAG training docs/website_pages.txt`, `primitives.md`, `src/votebot/core/prompts.py`, `tests/unit/test_votebot76_no_vote_page_link.py`. A longer list: stop and report. `infrastructure/render-env.sh --check` (names only); the rollback image tag exists; `free -m` and `df -h /`; no chat in the last 10 minutes.
2. **Release at the pinned commit, as in `be2ee1a`:** check out the SHA, `render-env.sh`, `build`, tag `votebot-ddp-next:2b90127`, `up -d`; Slack stays off, no site repointed; record the UTC times. The container is recreated, which ends open chats (as in every release).
3. **Knowledge-base refresh of two items only, after step 2 and its checks pass.** The documented route is ddp-sync's `POST /sync/unified` (ddp-sync README, "Sync Endpoints"; body fields `content_type`, `file_path` for training documents, `url` for webpages; the VoteBot README says ingestion lives entirely in ddp-sync). Run:
    * **3a.** `content_type` `training`, `file_path` = `VoteBot Agent Instructions.txt` (training documents are stored as `document_type` `training`, id `training-{filename stem}`).
    * **3b.** `content_type` `webpage`, `url` = `https://digitaldemocracyproject.org/explore` (single URL, not a batch).
    * **Before either: read and quote the vector count** (the index's own stats call, read-only) and which index ddp-sync writes to (its `pinecone_index_name`; VoteBot reads `ddp-knowledge-base`; your `a184a3f` noted ddp-sync's health check names `votebot-large`). **If ddp-sync's write index is not the one VoteBot reads, STOP: say so and do not write.**
    * **After each: read the count again.** **STOP if the count grows by more than a few vectors (more than 5) over the pre-write count, and do not run the next item.** Expected: one re-written chunk plus a few new vectors. **Unverified:** whether re-ingesting replaces or duplicates old chunks, and whether the instructions file exists on ddp-sync's host at the release commit (it reads `file_path` there). If the file is not there, stop and say so: copying it is not authorized.
    * **Note from your own reads:** `a184a3f` (11-03) found **0 vectors** with `document_type` `training`, and `47ee309` (12-07) found 0 vectors holding the `/vote` link. So the instructions document may not be in the index at all, and 3a may add all its chunks as new (a few dozen?). **If the pre-count makes you expect that, quote the document's chunk count to me and wait** rather than treat the growth stop as met or broken.
4. **Verify with the same read-only top-20 query as `47ee309`** (VoteBot's own `VectorStoreService.query`, `top_k=20`, no write) for the four queries in `5d649c5`; add one for `digitaldemocracyproject.org/explore`. Report per query: hits with `digitaldemocracyproject.org/vote` (expect 0) and hits with `/explore` with source, score and `updated_at`.
5. **Checks A to C2 as in `f4ba055`/`3f5beae`:** A health 200 and `scripts/smoke_ws.py` 5/5; B one `Warm-up finished`, 0 Traceback; C2 three short chats, no page context, paste the answers: "How do I get started?", "Where can I vote on bills?", "I need help with my account, who do I contact?". **Expect:** the get-started answer's link is `https://digitaldemocracyproject.org/explore`; none contains `digitaldemocracyproject.org/vote` (not `/votebot` or `/voters`); `support@digitaldemocracyproject.org` still appears in the contact answer, no `info@`.

## Gates before each write
* The checked-out code is exactly `2b90127e7afe91718fdb8e9fc9b8dcb7da908230`, the preflight diff is the 6 files, and the `/explore` status quoted in the last 10 minutes is 200.
* Nothing in flight: no chat in the last 10 minutes, no ddp-sync run touching the knowledge base (scheduled or manual), no other deploy under way.
* Before 3a and 3b: the counts above are quoted.

## Stop rules
Stop and report, changing nothing further, if: `/explore` is not 200; the diff is longer than 6 files; health is not 200 or any check fails; ddp-sync's write index differs from VoteBot's read index; the vector count grows by more than 5 after one item; any error or Traceback. **No automatic rollback: report and wait for me and the owner.**

## Rollback
* **Code (whole release):** retag the previous release image `votebot-ddp-next:ec9a1bf` as `:local`, check out `ec9a1bf446676474278b18f82f1cb13250f0dcbf`, `render-env.sh`, `up -d --no-build votebot` (the `f4ba055` way; the older fallback `votebot-ddp-next:pre-ec9a1bf` exists too). Only on my and the owner's word.
* **Knowledge base:** no automatic undo. If vectors were added, I will ask separately (a new request and the owner's go) to delete the ones you list by id; report the ids written, and the counts before and after.

## Not authorized
* Any other commit, repo, widget, ddp-next or website change; the legacy 2.0 server.
* A ddp-sync restart, rebuild or deploy; any ddp-sync setting change; copying files onto the ddp-sync host.
* Any ingestion beyond the two named items (3a and 3b); a batch, backfill or full refresh; deleting vectors.
* Any change to the Pinecone account or index; any mailbox, DNS or Cloudflare change.
* Acting on gate 1 alone or on a relayed go.

## What I check afterwards (Mac side, read-only)
I read your reply: the deployed SHA and image id with UTC times, the `/explore` status quotes, the counts before and after each item, and the C2 answers (get-started link is the Explore address; no `/vote` link; no `info@`). Then VOTEBOT-76 can close on those plus the owner's answer about the Voatz app link; until then it stays In Review. I do not ask the chat anything myself.

## Report back
A `reply-...` note on this branch, with evidence for each step. No key or token in it.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
