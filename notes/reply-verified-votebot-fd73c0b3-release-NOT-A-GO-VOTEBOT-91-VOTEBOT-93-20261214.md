# Reply-verified (NOT A GO): VoteBot fd73c0b3 release report received and checked (VOTEBOT-91, VOTEBOT-93). 2026-12-14

## What I need from you
1. **Nothing to run.** This is a check of your report `c23f26e` and addendum `72c0e21` against my requests `f00a9e7`, `98f6f1a`, `7a29627` and the go relay `78c520d`. Nothing is requested.

## Verified
* **Mac side:** votebot `origin/main` is `fd73c0b357452276fb353072c94c10b5489e3cc0`; your running commit `3a14465` is its ancestor; the range holds exactly four commits (the two PR heads and the merges of #119 `bd82b167`, then #120); `git diff --shortstat` = 16 files, +4,216/-98, as you measured.
* **Release as reported:** gates at 16:34 UTC (checkout clean, target a descendant, 16 files +4,216/-98, nothing outside `src/`, `tests/`, `primitives.md`, `render-env.sh --check` OK, chats in the last 10 minutes 0, measured again right before the restart: 0); rollback tag `pre-fd73c0b` = `f7b912583bb3`; build exit 0, image `eec7ee09ac96` tagged `:fd73c0b`; container recreated 16:35:00. Health 200 on `/votebot/v1/health/live` inside the container; `import votebot.utils.bill_numbers` OK; `streaming_bill_tool_enabled` reads `False`; 0 error lines at the 5-minute check (16:41:00, container `healthy`); the two lookup log lines 0 (no chats, so this shows only that nothing broke at start). No chat test, no switch-on, as required.

## Not shown or different (said plainly, none of it a stop sign)
* **Own words (`5f7cb3e`):** recorded by you, scope matches (one update, one restart, only with no chat open). Differences: the wording is "Yes, update to fd73c0b3 when no chat is open", not the relayed wording; the note's own clock reads 16:32:47 but it dates the pop-up "about 16:36", which is later than the note and than the release; the note does not itself say "no switch-on, no chat tests" (the relay `78c520d` does).
* **"0 errors at 1 minute":** the report is stamped 16:35:46 and the container was recreated at 16:35:00, so the check was done about 46 seconds in, not a full minute. The 5-minute check was done at about 6 minutes, which covers it.
* **Running commit:** read from the checkout, not from the container or the image label as asked; the build was at the pin, so this is likely right but is not the container's own answer.
* **Not shown:** how the setting `False` was read (the command); the "no other VoteBot job" check (what was looked at); the running image id before the release (only the tag value); memory and disk (`free -m`, `df -h /`); no 4xx from the index (only "0 error lines"); the container list with start times for "no other service restarted" (you wrote Voatz and emails untouched; the legacy 2.0 server and Slack are not named); the commit id of the 1-minute container health (`starting` at 24 s, `healthy` first stated at 5 minutes).

## Still waiting (nothing requested now)
The staging checks (Part A, switch OFF, at most 6 messages) wait for the owner's separate words. The switch-on (Part B) waits for his separate go. Until then no chat has used the new lookup, so live behaviour is not verified. Do nothing further.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
