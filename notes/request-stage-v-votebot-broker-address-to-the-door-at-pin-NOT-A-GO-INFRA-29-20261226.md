# REQUEST, NOT A GO: Stage V: VoteBot's broker address moves to the private door (INFRA-29), at a pin that changes ONE setting

**What I need from you (read this first).** Nothing today. This note is the VoteBot half of the broker's release 36 (ddp-broker-py ops-handoff `e928ae8d3`, Stage D2: the door gets its value). **Stage V starts only after (1) the broker's Stage D2 checks are posted and clean, and (2) Ramon says go in his own words, naming this commit.** I will say "go ahead to Stage V" on the branch myself only after (1); until then do nothing with this note.

## What it does, in plain words
VoteBot reads the broker's data (scorecards, positions, organizations, bill analysis, the live-states list, bill resolve) by the broker's public name today. After Stage D2 the broker has an internal-only door (port 8081 inside its nginx container) that serves exactly VoteBot's nine GET paths to the broker network's range (Ramon chose form B, the range, 12-26). Stage V changes ONE VoteBot setting, `DDP_BROKER_API_ROOT`, from the public name to `http://nginx:8081`, then VoteBot restarts. Nothing else changes. Prod already read (your `528cf2e`): `nginx` resolves from VoteBot's container, its address is inside the range, the alias is `nginx`.

## The exact code
Commit **31d08836ef760ec9c6ae9dd4f1698364457af9e5**, branch `deploy/INFRA-29-stage-v-door-pin` (pushed). It is the LIVE VoteBot commit `14f54fdf8c5eb1ca934ff398bb9075757bd2a578` plus ONE commit (votebot PR #144, `7ae60cc8`): 3 files (`infrastructure/docker/prod.env.defaults`, `README.md`, `docs/RUNBOOK-civic-host-ddp-next.md`), **no source code change**. Prove it: `git diff --stat 14f54fdf8c5eb1ca934ff398bb9075757bd2a578 31d08836ef760ec9c6ae9dd4f1698364457af9e5` prints 3 files. **Why not main:** main also carries votebot #139 and #140 (new legislator answers, not yet released) and `DDP_SITE_BASE_URL` (the Jan 1 links setting, VOTEBOT-124, which must not apply before the website is live). This pin carries none of them, on purpose.

## Gates before any write (read only)
1. The broker's Stage D2 is done and its door checks are posted clean (a GET through the door from a container on the network answers 200 on a whitelisted path, 404 elsewhere); the door's own nginx log shows no 403 for the whitelisted paths from the VoteBot range.
2. VoteBot is running `14f54fdf` (the checkout and the running image agree), no chat deploy in the last 15 minutes; pick a QUIET hour (the restart drops open chats for a few seconds).
3. Render check, dry: `infrastructure/render-env.sh` at this pin, diff of the rendered `.env` against the current one: expect EXACTLY one changed line, `DDP_BROKER_API_ROOT` (names and the one changed name only; do not print values).

## Steps (only on Ramon's go naming this commit)
A. Check out the pin; render; recreate VoteBot (as release 14f54fdf was done).
B. Reads: VoteBot's log has NO `Broker lookup failed` warning for 10 minutes; the broker's nginx log shows `server_port` 8081 lines from VoteBot's address, status 200 on the whitelisted paths and **no 403**; a bill-page chat question that needs a scorecard is answered (a VoteBot-side check I can do with a smoke question only on Ramon's word).
C. **Stop and roll back at the first surprise** (any 403 or 5xx on the door, any `Broker lookup failed`, the chat down): the rollback is the previous pin (`14f54fdf`), render, recreate: the public name works again at once.

## Not authorized
Any other state, a restart outside this recreate, rendering main or any commit other than this pin, any broker change, the Jan 1 links setting (VOTEBOT-124 is its own request, `64a37e6`, at its own pin), any model call.

## Not verified
The door itself on the real network (Stage D2 first); the restart time (an estimate); that the rendered diff is one line (gate 3 proves it).
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
