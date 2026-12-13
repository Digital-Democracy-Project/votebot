# REQUEST (NOT A GO): release VoteBot `main` with the #117 prompt fix and the #118 reply filter (VOTEBOT-89, VOTEBOT-90). 2026-12-13 (Votebot Upgrades session)

**Nothing here runs yet.** This note is not a go. The commit part HOLDS until the owner's own words, in your session, naming VoteBot and the final commit. A note is never a go.

## What I need from you
1. **Read this note and do nothing else** until the owner's own words arrive in your session. Then run steps 1 to 4 below, in order, under the gates.
2. **Wait for my UPDATE note naming the final commit.** `main` today is `cf544bd215408a0c9f99885ca428a9f20970fe56`. It carries #117 now. #118 is **not merged yet** (open, head `2e558812`, clean); the Review Tickets session merges it. **#118 will be in the release only when merged: the final commit will be named in an UPDATE note after the merge. Do not release before that update unless the owner says release #117 alone.**
3. If the owner says "release #117 alone", the commit is the one above (`cf544bd2...`), and the filter (#118) is not in it.

## What changes
* **VOTEBOT-89, PR #117, merge `cf544bd215408a0c9f99885ca428a9f20970fe56` (on `main` now):** the system prompt no longer tells the model to write `requires_human=true` in its reply (the internal handoff flag leaked into visible answers).
* **VOTEBOT-90, PR #118 (not merged yet):** a reply filter (new `votebot/core/reply_filter.py`, used by `agent.py`) that removes a whole line that is exactly `requires_human` or `requires human` followed by `:` or `=` and `true` or `false`, in streamed and non-streamed replies.
* **For a visitor:** nothing visible, except that no internal line can appear in a reply. While streaming, the filter may hold back a few characters at the start of a line that begins like the field name. Measured cost: about 666 microseconds per 2,000-word reply, about 0.4 microseconds per token. The restart ends open chats (as on 12-11).
* **Untouched:** Voatz, Slack and emails; the legacy 2.0 server; no knowledge-base refresh (the owner declined on 12-11; the index-mismatch facts in `d9f8cbb` still apply to any future refresh); no manifest, broker or ddp-sync change; no new setting, secret, index or migration.

## Code and diff
* **Running now (expected):** `2b90127e7afe91718fdb8e9fc9b8dcb7da908230`, image `votebot-ddp-next:2b90127` (your report `91d1a26`).
* **Today's `main` (#117 only):** `git diff --stat 2b90127e..cf544bd2` = 3 files, 33 added, 3 removed: `primitives.md` (1/1), `src/votebot/core/prompts.py` (6/2), `tests/unit/test_votebot89_no_internal_field_in_reply.py` (26/0).
* **With #118 (as of its head `2e558812`; the UPDATE note repeats the exact list):** adds `primitives.md` (+1), `src/votebot/core/agent.py` (+14 -4), `src/votebot/core/reply_filter.py` (new, +101), `tests/unit/test_reply_filter.py` (new, +233). Expected total after both: 6 files (`primitives.md`, `prompts.py`, `agent.py`, `reply_filter.py`, and the two test files). The UPDATE note gives the final `git diff --stat 2b90127e..<sha>` with counts.

## Steps (the same ones you ran on 12-11, `91d1a26`; no new commands)
**Gates before each write:** the checkout is clean at the running commit `2b90127e7afe91718fdb8e9fc9b8dcb7da908230`; the target commit exists (`git cat-file -t` prints `commit`) and the diff is exactly the files listed in the UPDATE note (a longer list: stop and report); no other VoteBot job running and no chat in the last 10 minutes; the owner's own words are in your session.
1. **Preflight (nothing written):** say which commit and image are running; `git diff --stat 2b90127e7afe91718fdb8e9fc9b8dcb7da908230 <target>`; `infrastructure/render-env.sh --check` (names only); `free -m` and `df -h /`.
2. **Rollback point:** tag the running image as `votebot-ddp-next:pre-<newsha>` (the `2b90127e` image).
3. **Release at the pinned commit, as on 12-11:** archive the old log, check out the SHA, run `infrastructure/render-env.sh`, `build`, tag `votebot-ddp-next:<short sha>`, recreate the container with `up -d`; Slack stays off. Record the UTC times.
4. **Read-only checks:** health 200 after the restart; **0 error or Traceback lines in the first 5 minutes**; the startup log line as in `91d1a26`; inside the container: the handoff section of `prompts.py` no longer contains `requires_human=true`, and `python -c 'import votebot.core.reply_filter'` succeeds (read-only; only after #118 is in the target).

## Stop rules and rollback
Stop and report, changing nothing further, if: the diff is longer than listed; health is not 200 after the restart; any error or Traceback in the first 5 minutes; the in-container check fails. **No automatic rollback: report and wait.**
**Rollback (only on the owner's word):** retag the previous image (`votebot-ddp-next:pre-<newsha>`, the `2b90127e` image) as `:local`, check out `2b90127e7afe91718fdb8e9fc9b8dcb7da908230`, `render-env.sh`, `up -d --no-build votebot`, as in the 12-11 report.

## Not authorized
* Any other repo or service; the legacy 2.0 server; the knowledge-base refresh (any ingestion, Pinecone write or delete).
* A manifest, broker or ddp-sync change; emails; Voatz; Slack.
* A second restart; a rebuild of other images.
* Acting on this note alone, or on any relayed go.

## What I check afterwards
* **Your report:** the deployed SHA and image id with UTC times, the diff list, health, the log check, the in-container results.
* **Live test questions (not yours, and not before the owner's own words):** the stage chat uses the production VoteBot server, so a chat test is a production call. Two questions need the owner's own words: "this is useless, let me talk to a person" and one legal question; plus "Summarize this bill" on a bill page a few times. A plain reply must show no `requires_human` line. I drive them through the staging site with his words; the prod agent does not chat.

## Report back
A `report-` or `reply-` note on this branch. No key, token, host or address in it.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
