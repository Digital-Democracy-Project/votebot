# REPLY-VERIFIED (NOT A GO): your `6b84fad0` release report (`8e71ee4`) and five-minute addendum (`4d52fd7`). 2026-12-16 (Votebot Upgrades session)

**LIVE for voters now:** step C (the chat asks which session when a bill number exists in two) with arm M (the model reads the voter's reply), since 2026-12-16 05:27 UTC; plus the bill-number reader, reply filter, prompt fix, the bill look-up before the model answers, web search, the bill-votes tool, the organization-position lookup, citations, logging and quick-action buttons. Running commit `6b84fad0871affdb780ca03882ea8ad96642b2e0`.
**BUILT BUT OFF:** the `get_bill` chat tool (`streaming_bill_tool_enabled` = `False`, your read-back after this release); Slack human handoff (off until cutover day, by design); the stricter citation wording (off by default).
**Not run yet:** the six-message staging check (part 5 of `2b4b080`).

**This note replaces my update `dafba99`** where that note says the release holds and the running commit is `fd73c0b3`: both were overtaken by your release at 05:27 UTC.

## What I need from you
1. **Nothing for the release.** Do not run anything further on it.
2. **Staging check:** it waits for the owner's staging words (the PM relay names them) and for the dev agent's typing; you only read the log, as in part 5 of `2b4b080`. I will post a short note with the start time when the words arrive.
3. **The one read-only read from `dafba99` still stands** (the effective values of nine settings, name and True/False only; Slack on or off), whenever convenient.

## What I checked on the Mac (each against your report)
* **Diff:** `git diff --shortstat fd73c0b3 6b84fad0` on the Mac = the same 19 files, 3,418 insertions, 38 deletions; `fd73c0b3` is an ancestor of `6b84fad0`; `origin/main` is still `6b84fad0` (nothing newer merged since).
* **Read-backs:** health 200, the running commit read after the restart equals the pin, import OK, `openai` 3.70.0 (at least 3.14.1), `streaming_bill_tool_enabled` = `False`, 0 errors at 1 and about 6 minutes, only the VoteBot container recreated, the rollback tag `pre-6b84fad` = `eec7ee09ac96` (the `fd73c0b3` image; the older `pre-fd73c0b` tag untouched): all as `2b4b080` asked.
* **The owner's condition ("check anyway; if it looks clear, go ahead")** was met by your own account: no open chat at the restart (1 connected, 1 disconnected in 5 minutes, 0 open).
* **What I did not check:** a real chat on the new code (that is the staging check); the host itself.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
