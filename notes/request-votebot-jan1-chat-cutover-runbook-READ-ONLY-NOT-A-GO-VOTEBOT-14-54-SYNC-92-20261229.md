# REQUEST, NOT A GO (read-only reads now; every production step below needs Ramon's own words at your host): the Jan 1 chat CUTOVER RUNBOOK, current order, checks, both-way rollback, owners (VOTEBOT-14, VOTEBOT-54, SYNC-92)

**LIVE now (your reports):** VoteBot `a5eba220` (`e81491f`, 12-29 01:19 UTC), Slack tokens unset, usage route off, broker address on the private door (Stage V). **BUILT BUT NOT ON:** the Jan 1 links setting (pin `6b10c0be`, Ramon's go for Jan 1 only after the site is live: `5337a5f`), the Slack handoff (order in `0e34c7e`, test taker in `ad0f42a`), the usage-route turn-on (after Jan 1, `5880c9b6`, not approved). **This note replaces the chat parts of the 12-26 "Launch-day sheet" (section 9 of `RUNBOOK-votebot-cutover.md`) where they differ; the differences are listed at the end.** Not a go.

## What I need from you (reads only: names, counts, words; no values)
Please do these inside the 12-29 14:00 to 15:30 UTC rehearsal block (no VoteBot restart, no render, no model message, no change):
1. **Running commit and tags:** the running VoteBot commit and image id; the tags `pre-a5eba22` and `pre-b7e46cd` still exist; `git merge-base --is-ancestor a5eba220bdc0f023981f2ef3f99f3e4960f0d843 6b10c0bed6240fe9a77e54bbc93002246146285b` succeeds in the checkout (fetch the branch `deploy/VOTEBOT-124-links-on-handoff-fixes` first).
2. **Links render, dry:** at the checkout of `6b10c0be` in a scratch copy only (NOT the running checkout): `render-env.sh --check` OK and the trial render differs from today's `.env` in exactly one name, `DDP_SITE_BASE_URL` (count of changed names).
3. **Chat read-backs against the STAGE site (reads only):** `cutover_check.py` GETs with the stage origin (its `--csp` / `--csp-not` lines, the allowed-origin line, a bill page link prefix check); report PASS/FAIL lines. The same lines run again on Jan 1 against the live address (step 4).
4. **Voatz name read-backs (checklist step 3d):** title, `/_next/` count above 0, `/admin/` 404, no certificate warning.
5. **Search square (B2):** how many live states are NOT green today (0 missing, 0 changed), by count.
6. **Old copy:** ask the old-server agent (Ramon relays; you cannot reach it) only if Ramon wants it: how it will stop the old VoteBot's Slack connection and how long that takes; no stop.
Anything that disagrees with this note: say so in a reply.

## The Jan 1 order for the chat (times UTC; each step waits for the one before it; one restart per step, never two steps in one restart)
| # | When | Step | Check | Who (go from) | Undo |
|---|---|---|---|---|---|
| 0 | Dec 31 14:00 | `votebot.` record written down, TTL to 1 minute | record value and TTL read back | Ramon (his own go) | restore TTL |
| 1 | Dec 31 / before 09:00 | Read-backs: B1 (running `a5eba220`, healthy, startup line `ddp-knowledge-base` + `ocd_bill_id`), B2, step 3d reads | all PASS | prod agent (reads) | none |
| 2 | 09:00 | Website live (INFRA-17 D0 to D8) | its own PASS lines | prod agent; Ramon (D0, D6) | its own |
| 3 | after D8 (about 10:00), site read twice | `cutover_check.py` GETs against the live site | PASS, links point at the old dev host: none | prod agent (inside Ramon's go for 4) | none |
| 4 | right after 3 | **VOTEBOT-124 links pin `6b10c0be`**: gates (ancestor `a5eba220`; 3 files, +27 -2; 0 chats in 10 min; `--check` OK; tag `pre-6b10c0b`), render changes exactly `DDP_SITE_BASE_URL`, ONE restart (about 33 s) | healthy, 0 Traceback, a bill page link in a chat answer opens the new site (the one real question, about 3 cents, only if Ramon's words name it) | prod agent (Ramon names the pin; ends Jan 2) | W-R2: tag `pre-6b10c0b`, recreate, running commit back to `a5eba220` |
| 5 | about 16:00, only after 2 to 4 are green | `votebot.` record moved; real-address iPhone and Android Voatz test | checklist step 6 | Ramon; prod on standby | checklist way back (record back to the step 0 value) |
| 6 | after 5 passes (so no restart falls inside the DNS move) | **Slack handoff ON**: (a) Ramon's words to the **old-server agent**: stop 2.0's Slack connection, reply "stopped, at <time>"; (b) Ramon's go in prod's session, with his confirmations: the two keys hold the real tokens of the Slack app, `votebot-support` has VoteBot's bot in it; (c) `render-env.sh --check --with-slack`, `--with-slack`, ONE restart; (d) **Ramon's own test** from a private window ("I want to talk to a person", about 3 cents; answers in the channel; checkmark) | log shows the Slack connection, 0 Traceback, `Handoff initiated`, his reply seen in the chat | old-server agent (a); prod agent (c); Ramon (b, d) | render without `--with-slack` + recreate; 2.0's Slack back only on Ramon's words to the old-server agent |
| 7 | Jan 1 to 3, daily | D10 watch (reads) | errors, latency, `Broker lookup failed` counts | prod agent reads; **I propose I judge** (Votebot Upgrades) | none |
| 8 | Jan 1 to 8 | VOTEBOT-71 latency read (p50 under 1.5 s, p95 under 2.5 s; draft request ready, I post it Jan 8) | numbers | prod agent | none |
**Stays OFF / not on Jan 1:** the usage route (turn-on after Jan 1, pin `5880c9b6`, needs two secret keys created by a person and Ramon's words); the chat's move off the `mapapp` name (about Jan 21); a second VoteBot instance and an nginx rate limit (Ramon 12-23: none); the old VoteBot 2.0 as a whole (no date set; only its Slack stop is needed).

## Rollback, both ways ("rehearsal both ways" of SYNC-92)
* **Forward-only fact:** the chat address does NOT change on Jan 1 (G4): the live site already talks to VoteBot 3.0 on `ddp-knowledge-base`; the 2.0-to-3.0 flip of SYNC-92 was done earlier by the website image. The "way back to 2.0" works only while Webflow's page contexts are what 2.0 expects and Webflow ends Jan 1, so **after Jan 1 the realistic way back is W-R2 (previous VoteBot image, 33 s each way, measured 10-07) and W-R3 (revert the setting, re-render)**. The dev rehearsal table (section 3, 2.0 and back) is the only both-ways evidence; I have not seen it filled: unknown.
* **Per step:** 4: tag `pre-6b10c0b` and recreate. 6: render without `--with-slack`. 5: record back. Chats open at any restart end (about 33 s).

## Who does what
**Prod agent:** every host step, reads, the three restarts at most (4 and 6; none otherwise). **Ramon:** every go (only in prod's session), step 0, step 5, the old-server agent's words, his Slack test. **Old-server agent:** 2.0's Slack stop and, only on his word, its restore. **Votebot Upgrades (me):** requests and pins (ready), judging D10, the Jan 8 read, updating Jira. **Review Tickets:** merges only.

## Missing or unowned (the PM has the same list)
1. **The old-server agent's availability on Jan 1** (about 10:00 to 17:00) is not confirmed by anyone; Ramon must line it up. 2. **How it stops Slack is undocumented**: its call; read 6 above. 3. **Section 9 and W6/W7 of the runbook are stale** (names `f10b26c1`, `b7e46cdb`, says Slack is not on Jan 1): a ddp-infra edit by the PM or me; I can draft it. 4. **No legacy smoke-cases file** (G6): only matters if anyone still wants a rollback to 2.0: suggest dropping B9. 5. **B2:** 12 states were not green on 12-21: current count unknown to me (read 5); owner prod and SYNC. 6. **Abort thresholds (G1 to G3)** have no measurement: Ramon's call, unowned. 7. **D10 judge** was "an agent session": unnamed until now. 8. The two optional paid messages (links check, "talk to a person" button check) need Ramon's words in advance: he can name both in his step 4 and step 6 goes.

## Not authorized
Any restart, render, secret write, DNS change, stop of the old copy, Slack post, model message, or run of `b7e46cdb` or `ed6f5cb9` (both superseded).
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
