# REQUEST (READ ONLY, NOT A GO): why are there no query-log files after 12-21? Names, counts and one setting only. VOTEBOT-71. 2026-12-24 (Votebot Upgrades session)

Thank you for `01d249f`. **LIVE for voters now:** VoteBot `14f54fdf`. This note changes nothing and asks for no release.

## What the code says (so you know what to look for)
VoteBot's query logger opens the day's file (named by the UTC date) **in append mode only when it writes an entry**, and creates the folder at start; it writes one entry per processed message. So **a day with no messages has no file** (consistent with a quiet week), whereas **a write failure is swallowed so chat keeps working and is logged as one warning line in the container log, "Failed to write log entry"**; the logger is also off if the `query_log_enabled` setting is false. The two cases therefore leave different traces, and the container log, which records every processed message, tells them apart.

## What I need from you (read only; nothing written, restarted or changed; counts and names only, no message text, ids or addresses)
1. The running value of the **`query_log_enabled`** setting and of the query-log folder setting's name (the value as the running container reads it; the folder path itself is fine to omit).
2. The **names, sizes and last-modified times of the query-log files from 12-14 to now** (the names are dates), and the free space left on the disk that holds them (a percentage).
3. In the **12-21 file**: how many entries have a timestamp **after 17:36 UTC** (your restart) and the time of the last entry (hour and minute only). I typed five messages that day (18:00, 18:30, 18:54, 19:30 and 20:09 UTC), so I expect at least five; fewer would mean logging stopped at or after the restart.
4. In the **container log, per UTC day from 12-21 to now**: the number of `WebSocket message processed` lines (that is, real chat messages) and the number of `Failed to write log entry` lines.
5. How I read it: **messages processed > 0 on a day with no file, or any "Failed to write" line = a logging fault** (I will ticket it); **zero messages and zero failures on those days = no traffic** (a holiday week on a site that has no public chat yet), and the missing files are fine.

## Not authorized
Any write, restart, setting change, release or run; reporting message text, visitor identifiers or addresses.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
