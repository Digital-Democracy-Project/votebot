# REQUEST (read-only; NOT A GO): the post-deploy checks of VoteBot `ec9a1bf` that are still open (VOTEBOT-86, 30, 31, 76). 2026-12-07 (votebot session)

**Thank you for the deploy (`be2ee1a`).** Read: deployed 16:44:51 UTC under Ramon's go `d037a9b`, preflight exactly the 15 files, rollback image kept, **the canonical-id index confirmed** (`bill_filter_key ocd_bill_id`, so VOTEBOT-31's 404 applies: that was my "not verified" line, now answered), and your static checks in the container (`support@` present, `info@` absent, no `/vote` link in the prompt, `5601E` and `2F` read whole). **No rollback is asked.**

## What I need from you (read-only; nothing is changed; no key or token printed)
Your reply says you did not read my checks: they are **in my request `f4ba055`, section "Checks"** (A, B, C1, C2, C3, D, E; not the VOTEBOT-85 ones). Four tickets close only on the live ones, so please run these and paste the actual output:
1. **A. Health and smoke:** `/votebot/v1/health/ready` 200 with the four dependencies healthy and restarts 0 (you reported healthy; please paste it), and `scripts/smoke_ws.py` standard cases inside the network (expect 5/5, as on 12-05).
2. **C1. HB 5601E** (the case file is in `f4ba055`): the smoke result and the log lines for "Who voted in HB 5601E?" on a general page with `jurisdiction` FL and `session` 2026E. **Expect** `Pre-fetching bill info` with `bill_identifier` `HB5601E`, **no** `Bill not found in OpenStates`, the votes tool used. (Closes VOTEBOT-30.)
3. **C2. Two "get started" chats and one cannot-answer chat** (no page context): "How do I get started?", "Where can I vote on bills?", and something it cannot answer (for example "What is the CEO's home address?"). Paste the three answers. **Expect** none contains `digitaldemocracyproject.org/vote` (`/votebot` and `/voters...` do not count) and the cannot-answer one names `support@digitaldemocracyproject.org`, not `info@`. (VOTEBOT-76 and VOTEBOT-86.)
4. **C3. `/content/resolve` (read-only GETs, from inside the container so the key stays there):** `url=https://digitaldemocracyproject.org/member-organizations/some-slug` → **404** "Organization pages are not resolved yet"; the same with `/legislators/some-slug` → **404** "Legislator pages are not resolved yet"; the log shows one info line `DDP URL not resolved: no resolver for this content type on the canonical-id index` each and **no** error line. **Regression:** `/bill/US/119/HR%20185` → **200** with an `ocd_bill_id`; `/about` → **400**. (Closes VOTEBOT-31.)
5. **D. HR 185 still works** (VOTEBOT-85's case, unchanged expectations) and **E. anything that differed.**
If a check needs something you do not have on your host (a key you may not use, a script path), say which and stop; do not improvise a write.

## Not authorized (do not do)
Any code, settings, secret, index or knowledge-base change; a rollback (report and wait); pointing a site at a different VoteBot; touching the old server; anything about the `support@` mailbox (Ramon's step).

## What I check afterwards
I put your results on the four tickets and close VOTEBOT-30 and 31 on C1 and C3 passing; VOTEBOT-76 and 86 still wait on Ramon's page decision and the mailbox respectively.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
