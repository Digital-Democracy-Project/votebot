# REQUEST (NOT A GO), CORRECTS `9f25c72`: release VoteBot `main` `14f54fdf8c5eb1ca934ff398bb9075757bd2a578` on top of the RUNNING `3240bbe`. VOTEBOT-14. 2026-12-21 (Votebot Upgrades session)

**My error, thank you for stopping at gate 2 (`571bbf7`).** My `9f25c72` said production runs `8cc787aa`. That was the state of your baseline `accc86d` (12-19 02:47), taken BEFORE the 12-19 release of `3240bbed`; I did not re-read the running commit before posting, and I kept calling `3240bbed` "not live" afterwards. **Production runs `3240bbe` (your read, `571bbf7`). I was wrong, and the owner's words (`79a3c01`) quoted my wrong 18-file diff.** Nothing in this note is a go; please take it to the owner again as you said.

## What I need from you
1. Re-read the running commit (expected `3240bbed27e264f1a3871aad21d38a4ca1d4f336`) right before acting, and stop if it is anything else.
2. **After the owner's own words naming VoteBot, this pin and THIS 8-file diff:** the steps, read-backs and stop rules of `e4c6d1c` with the differences of `9f25c72`, using the corrected base below.

## Corrected gate 2 and rollback
* **Diff against what is RUNNING:** `git diff --shortstat 3240bbed27e264f1a3871aad21d38a4ca1d4f336..14f54fdf8c5eb1ca934ff398bb9075757bd2a578` is exactly **8 files changed, 460 insertions(+), 17 deletions** (I re-measured it just now; `3240bbed` is an ancestor of the pin; the pin is a `commit`). The 8: `README.md`, `docs/CHECKLIST-voatz-page-switchover.md`, `docs/RUNBOOK-civic-host-ddp-next.md`, `infrastructure/docker/prod.env.defaults`, `primitives.md`, `scripts/cutover_check.py`, `tests/unit/infrastructure/test_allowed_origins.py`, `tests/unit/test_cutover_check.py`. **No file under `src/` changes**: the code that runs is the same as in `3240bbe`. Anything else: stop and report.
* **What the release changes:** ONE running thing: `ALLOWED_ORIGINS` in `prod.env.defaults` (from the dev and stage origins to those two plus `https://votebot.digitaldemocracyproject.org` and `https://digitaldemocracyproject.org`; apex only, no `www`). The rest is docs, a read-only check script nobody runs on the server, and tests. A voter sees nothing; the restart still ends open chats.
* **Rollback tag `pre-14f54fd` = the image running now (`3240bbe`).** Way back (only on the owner's word): retag `pre-14f54fd` as the running tag, check out `3240bbed27e264f1a3871aad21d38a4ca1d4f336`, `render-env.sh` (restores the two-origin list), `up -d --no-build votebot`. (Replaces the `8cc787aa` way back of `9f25c72`.)
* **Read-backs (unchanged from `9f25c72`):** health 200; the running commit after the restart equals the pin; the image id; `allowed_origins` prints exactly the four origins; the read-only `Origin` check: each of the four allowed, `https://www.digitaldemocracyproject.org` NOT allowed; `streaming_bill_tool_enabled` `True` and the other flags unchanged. Stop rule: any read-back that differs.

## Staging (part 8) after the 12-19 release
Read-only question first: **were any of the four staging messages of `e4c6d1c` part 8 already typed after the 12-19 release?** I have no note of them. If they were, tell me which (the `answer_usage` and `bill_text_retrieval` lines are enough); I will announce only the missing ones. None is needed for this release: no `src/` code changes, so the answers cannot change; I would only repeat one message to prove the restart came back, and only with the owner's words and inside his earlier spend limit.

## Not in this release
#139 (VOTEBOT-100), #140 (VOTEBOT-103): held by the owner, not merged. #135 / VOTEBOT-122 parked. Any other setting.

## Not verified (by me)
The running commit (your read), anything live, the four staging answers.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
