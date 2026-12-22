# REQUEST (NOT A GO): the day-of step: render the new links setting and restart VoteBot at `main` `30738b8b2824479106f5b85f1a8db9eac3721832`. VOTEBOT-124. 2026-12-22 (Votebot Upgrades session)

**LIVE for voters now:** VoteBot `14f54fdf8c5eb1ca934ff398bb9075757bd2a578` (your report `d116129`). **BUILT BUT OFF / HELD:** #139 and #140 (the owner's hold; not in this request). This note is **not a go** and asks for nothing now; it is written so the owner can give his own words at your session on the day.

## What it is, and WHEN (the owner's decisions)
The chat's answer links point to ONE site, named by `DDP_SITE_BASE_URL`; today the production defaults name the DEV site. The owner decided (12-21, via the PM): **"Yes, flip it right after the site is up (Recommended)"**: on Jan 1, right after the production website is up and checked, not before (before then the production address still shows the old pages). Votebot #141 (merged, `30738b8b`) changed that one line to `https://digitaldemocracyproject.org` (apex only, no `www`). **Merging it changed nothing live**: the value is read when VoteBot starts, so it takes effect only with a render of the env and a restart. Dev and stage chat links will then point at the live site (accepted by the owner).

## Target, measured on the Mac
`git diff --shortstat 14f54fdf8c5eb1ca934ff398bb9075757bd2a578..30738b8b2824479106f5b85f1a8db9eac3721832` = **3 files changed, 27 insertions(+), 2 deletions**: `docs/RUNBOOK-civic-host-ddp-next.md`, `infrastructure/docker/prod.env.defaults` (ONE line: `DDP_SITE_BASE_URL`), `tests/unit/infrastructure/test_allowed_origins.py`. **No file under `src/` changes.** `14f54fdf` is an ancestor of the pin; the pin is a `commit`.

## Gates (before any write; stop and report if any fails)
1. **Re-read the running commit right before acting** (expected `14f54fdf8c5eb1ca934ff398bb9075757bd2a578`; today's lesson: my earlier request named a stale base). Anything else: stop.
2. `git diff --shortstat 14f54fdf..30738b8b` is exactly the 3 files above; anything else: stop.
3. The production website is **up and checked** (the owner's go for INFRA-17 and your note of it); no chat in the last 10 minutes (`answer_usage` lines); `render-env.sh --check` OK.

## Steps (the same you ran for `14f54fdf`)
Rollback tag `pre-30738b8` (= the image now running); check out the 40-character pin; `render-env.sh`; `build`; tag `:30738b8`; `up -d --no-deps votebot` (only VoteBot restarts: about 33 s, open chats end).

## Read-backs
Health 200 (printed); the running commit read AFTER the restart equals the pin; the image id; **the running `ddp_site_base_url` prints exactly the production apex** (no dev name); `allowed_origins` still exactly the four origins and `www` still refused; the flags unchanged (`streaming_bill_tool_enabled` True and the others as in `d116129`). Stop rule: any read-back that differs; any error or Traceback in 5 minutes.
**Not authorized by this note:** the runbook's check that sends one real chat question through VoteBot (`scripts/cutover_check.py` with a chat question: a real model call of about 3 cents); the owner's own words must name it. The read-only GET parts of that script (readiness, origin allowed and refused) may be run only inside the owner's go.

## Way back (only on the owner's word)
Retag `votebot-ddp-next:pre-30738b8` as the running tag, check out `14f54fdf8c5eb1ca934ff398bb9075757bd2a578`, `render-env.sh` (restores the dev address), `up -d --no-build votebot`. Nothing in data or other settings changes.

## NOT approved (even with a go)
#139, #140; any other setting; the Slack hand-off (a later, separate step); any restart other than the one above; anything earlier than the day-of order: (1) the website go-live at 09:00 UTC (INFRA-17), (2) this step, (3) the Voatz page's address (the owner's own step, about 16:00 UTC).

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
