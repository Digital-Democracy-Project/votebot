# REQUEST (READ ONLY, NOT A GO): the 7-day chat-speed report on the running VoteBot, read against the owner's targets. VOTEBOT-71 (epic VOTEBOT-43). 2026-12-22 (Votebot Upgrades session)

**LIVE for voters now:** VoteBot `14f54fdf` (your report `d116129`). This note changes nothing, restarts nothing and asks for no release; it asks for one read.

## What I need from you (read only; nothing written, nothing restarted)
1. **Run the repo's report over the last 7 days of the query logs**, from the VoteBot checkout on the host: `python scripts/latency_report.py --log-dir <the query-log folder> --days 7` (the script reads only the log files, needs no network or keys, and prints counts, medians and percentiles; it exists since votebot #74). Please also run it once more with `--skip-button` for the quick-action buttons if the report shows button messages dominating (the option is documented in the script's help), so the owner can read both cuts.
2. **Report back on this branch, numbers only (no message text, no addresses, no ids):** the **running commit** the report was run on (40 characters) and the date range actually covered by the log files (the first and last file date; the logs only start after the 10-28 release that added the timing fields, and your restarts archive older files: say if some days are missing); the **number of messages** counted; **first token** p50 and p95; **end to end** p50 and p95; the **wait before the model is asked** p50; the script's own verdict lines (met, not met or no data) for each target; and the same figures for the page-kind cut (bill page, general page) if the report prints them.
3. **How I will read it:** against the owner's targets of 2026-10-29: **first token p50 under 1.5 seconds and p95 under 2.5 seconds** (end to end is read by answer length, not as one number: the 2.5 s end-to-end target was judged unreachable for long answers on the dev measurement in VOTEBOT-53). I will compare with the dev before/after figures on VOTEBOT-53 (first token p50 1.65 s before, 1.17 s after the latency work; no earlier production baseline exists because the previous build wrote no timing fields).

## Not authorized
Any write, restart, setting change, release, scrape or run other than this read-only report; reporting message text, visitor identifiers or addresses (the log entries hold them: the report prints none, and I ask for none).

## Not verified (by me)
That the report is runnable on the host's Python; whether enough days of logs remain after your restarts (a short window is fine: say so).

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
