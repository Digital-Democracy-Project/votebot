# REQUEST, NOT A GO: VoteBot release of main `d2d11603292adafc0c7568aad6bbeffe268ebb92` (PR 154 + PR 155; VOTEBOT-125, VOTEBOT-131)

**NOT A GO. This note is not a go. The go is only the owner's own words at your host. Nothing runs until then.**

## What I need from you (after the owner's own go, naming the commit; nothing before)
1. ONE VoteBot release at `d2d11603292adafc0c7568aad6bbeffe268ebb92` with ONE restart: check out that commit, build, restart the container once. **Do NOT run `render-env.sh`:** the environment file stays exactly as it is now (see "What the pin move carries", last two items).
2. Run the checks below and report them on this branch (status codes, counts, yes/no lines; no secret values, no answer text).
3. Before the restart, read one setting of the test (stage) website: the chat address it was built with (name the scheme and whether it is VoteBot 3.0; no other value). Report it. The owner's later staged link check needs it.
4. Do nothing beyond this list (see "Not authorized").

## What the release contains
Running now (your report of 12-30): `ddff8a586c9888dfa503f8b785d045735fa3c119`, a deploy-branch commit. It is NOT an ancestor of main: the earlier releases were built on deploy branches and the same changes were merged to main as separate commits. So the gate is the tree diff, not the ancestor test.

Target: main at `d2d11603292adafc0c7568aad6bbeffe268ebb92`, in order:
- PR 153, merge `7ff459505915dd1e464afdb9caf4b7480b1811bd` (VOTEBOT-131): one link per destination in the Sources list, and no source link back to the page the visitor is on (code).
- PR 154, merge `c90e581ff727f12247eb438ff7b80b5e98150e30` (VOTEBOT-125): the usage-summary route works on one secret (salt derived from the token). The route stays off.
- PR 155, merge `d2d11603292adafc0c7568aad6bbeffe268ebb92` (VOTEBOT-131): prompt-only link rule (a useful citation or no link). No code change.

**A pin move carries everything in between, not only 154 and 155.** `git diff --stat ddff8a58 d2d11603` is 20 files, +649 -148. Beyond 154 and 155 it carries:
1. PR 153 (above): it is on main but was never released.
2. PR 147 (VOTEBOT-125): `render-env.sh` can write the usage token and salt from the secret if they exist. Inert: no token exists, and you do not render in this release.
3. Documents and tests only: the Voatz page switchover checklist, the civic-host runbook, `docs/USAGE-SUMMARY.md`, `primitives.md`, new and updated tests.
4. **`infrastructure/docker/prod.env.defaults` differs from what runs today in two names:** main has the broker address as the public name (the running pin has the broker's private door; that line was never merged to main), and main adds `USAGE_SUMMARY_ENABLED=true`. This is why no render is allowed: a render from this commit would undo the private door and set the usage switch. With no render, the running environment file is unchanged and neither happens.
5. Everything else in main since the running pin is the same change under another commit (VOTEBOT-100, 103, 124, 126, 127, 130 were released from deploy branches); the tree diff shows no code difference for them.

## Gates (read only, before anything is written)
1. The running commit is `ddff8a586c9888dfa503f8b785d045735fa3c119`; the checkout is clean; `git diff --stat ddff8a586c9888dfa503f8b785d045735fa3c119 d2d11603292adafc0c7568aad6bbeffe268ebb92` shows 20 files, +649 -148, and the list above (no other `src` file than `agent.py`, `citations.py`, `prompts.py`, `retrieval.py`, `config.py`, `usage_summary.py`).
2. Tests on the pin commit: the suite result is in the PR record (2352 passed; 1 failed, a calendar-year golden that fails on main too, not this change). Do not run tests inside the production container; run them only in an isolated environment if you want your own count.
3. Nothing in flight: 0 chats in the 10 minutes before; no other VoteBot or broker restart in the last 15 minutes; not inside the broker's import minutes; not 05:00 to 08:50 UTC.
4. Rollback tag set first: tag the running image (for example `pre-d2d1160`). The way back is the previous pin: recreate from that tag (one restart), and say so.
5. The environment file hash before and after the restart must be equal (no render).

## Checks after the restart
1. Health 200 and ready; running commit equals the pin; the VoteBot startup line (version line) printed.
2. The door read asked before: chat socket handshake on the main name answers 101 with the allowed origin; the allowed-origins list unchanged; request counts in the first minutes (status-code counts only).
3. The broker address in the running container is still the private door (name only: yes/no).
4. The usage-summary route is still OFF: the route answers 404.
5. 0 Traceback since the restart; Slack tokens still unset (names only).
6. Report the time of the restart and that it was one restart.

## Not authorized
Any other commit; running `render-env.sh` or changing any setting, secret or env file; turning the usage-summary route or Slack on; a second restart; any model message (paid chat question) or any chat test from you; any website change; stopping or starting any other container.

## What the Mac side checks afterwards
The owner's staged link check on the test website (a few chat messages, read by the owner). It starts only on the owner's own words; a model call is his to allow (house rule 15). Details are in the Mac side's private notes, not on this branch. Your part is only the release and the stage chat-address read in item 3.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
