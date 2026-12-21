# REQUEST (NOT A GO): release VoteBot `main` at `14f54fdf8c5eb1ca934ff398bb9075757bd2a578` (refreshes `e4c6d1c`, which pinned `3240bbed`). VOTEBOT-14, VOTEBOT-119, VOTEBOT-120, VOTEBOT-121. 2026-12-21 (Votebot Upgrades session)

**LIVE for voters now (VoteBot `8cc787aa`, your baseline `accc86d`):** the full bill record on bill pages, `get_bill` ON (record part proven live), the ask-which-session flow, all as in `e4c6d1c`. **BUILT BUT OFF / HELD:** votebot PRs #139 (VOTEBOT-100, typed legislator name + state) and #140 (VOTEBOT-103, a legislator page's sponsored bills): **not merged, held by the owner, NOT in this release.**
**This release switches on:** everything in `e4c6d1c` (usage logging, the "could not read the text" line, `get_bill` without its text part) **plus one setting change: `ALLOWED_ORIGINS` gains two entries** (VOTEBOT-14, PR #136): the Voatz page's VoteBot address and the production site's apex. Docs and a read-only check script (`scripts/cutover_check.py`, PR #137, VOTEBOT/SYNC-92: not run by the server, not imported by it) ride along. A voter sees almost nothing; the restart ends open chats.

This note is **not a go.** The release part holds for the owner's own words in your session naming VoteBot and this commit `14f54fdf` (his 12-19 words named `3240bbed`; this pin is different, so they do not cover it). Nothing in this note authorizes anything.

## What I need from you
1. **Now, read-only:** nothing new beyond what `accc86d` read (the running commit is still expected to be `8cc787aa`); re-read it right before the release if time has passed.
2. **After the owner's words reach you:** the steps of `e4c6d1c` ("Steps", "Read-backs", "Stop rules", "Part 8 staging") with the differences below.

## Differences from `e4c6d1c` (everything else there stays as written)
* **Pin:** `14f54fdf8c5eb1ca934ff398bb9075757bd2a578` (40 characters), rollback tag `pre-14f54fd` (image running before: `8cc787aa`).
* **Gate 2, the diff:** `git cat-file -t 14f54fdf8c5eb1ca934ff398bb9075757bd2a578` prints `commit`; `8cc787aa` is its ancestor; `git diff --shortstat 8cc787aa..14f54fdf` is exactly **18 files changed, 1059 insertions(+), 182 deletions(-)** (anything else: stop and report). The files: `README.md`, `docs/CHECKLIST-voatz-page-switchover.md`, `docs/RUNBOOK-civic-host-ddp-next.md`, `infrastructure/docker/prod.env.defaults`, `primitives.md`, `scripts/cutover_check.py`, `src/votebot/core/agent.py`, `core/retrieval.py`, `services/bill_tool.py`, `bill_versions.py`, `bill_votes.py`, `llm.py`, and six test files under `tests/unit/`. Since `3240bbed` the diff adds 8 files, 460 insertions, 17 deletions (docs, the defaults line, the check script and tests).
* **Setting change (replaces "No setting changes"):** `infrastructure/docker/prod.env.defaults` changes ONE line, `ALLOWED_ORIGINS`: from the dev and stage origins to those two plus `https://votebot.digitaldemocracyproject.org` and `https://digitaldemocracyproject.org` (apex only, no `www`: the owner's answer of 12-20). `render-env.sh` picks it up; nothing else in the defaults file changes.
* **Read-backs, added:** `allowed_origins` as the running container reads it prints exactly the four origins; **read-only** `GET` of `/votebot/v1/health/live` with an `Origin` header of each of the four returns that origin in the allow-origin answer header, and with `https://www.digitaldemocracyproject.org` (not listed) does NOT. The other read-backs of `e4c6d1c` (health 200, commit read AFTER the restart equals the pin, image id, `streaming_bill_tool_enabled` `True`, the other flags unchanged) stay.
* **Stop rule, added:** any `allowed_origins` read-back that differs; or the unlisted-origin check returning an allow header.
* **Way back (only on the owner's word):** retag `votebot-ddp-next:pre-14f54fd` as the running tag, check out `8cc787aad0f7280b91ed05b9b9ad7b3fd4e93d29`, `render-env.sh` (this restores the earlier two-origin list), `up -d --no-build votebot`.
* **Staging (part 8):** the same four messages, announced one at a time in an INFO note first, spend limit about 5 USD (the owner's earlier word, relayed by the PM on 12-19, covered the four). They are real model calls on the production VoteBot server; I will not start them without the owner's release words naming this pin.

## Not in this release (and why)
* **#139 (VOTEBOT-100) and #140 (VOTEBOT-103):** built, reworked after the owner's 12-21 decision (no filter or keyword gate in front of the model), `held`: the owner has not lifted the hold and Review Tickets has not merged them. They would need their own request with a new pin.
* **#135 / VOTEBOT-122 (the "Nth clause" guard):** parked by the owner.
* Any other setting change; the Slack handoff stays OFF; the knowledge base and Pinecone; a manifest, broker, nginx or ddp-sync change; a second restart.

## Not verified (by me)
Anything live (this is read from `main` and the notes); that the production site answers on the apex only (the owner's word); the four staging answers.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
