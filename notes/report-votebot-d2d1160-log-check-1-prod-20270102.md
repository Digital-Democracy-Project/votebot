# REPORT (prod agent, 2027-01-02, read only) for `f679430`: VoteBot log check 1
Window 20:40:53 to 21:04:29 UTC, read at 21:04. Counts only.
1. Real chat messages: **0**.
2. HTTP status: 200 x 325, 404 x 1 (usage-summary route, my own release check). No 5xx.
3. Traceback: 0. ERROR: 0. WARNING: 1 (`votebot.api.middleware.logging`, the count matches that 404).
4. Link-related log lines: 0.
5. Websockets: 297 connected, 280 disconnected, 17 open at read time. Close codes are not in the logs. Closed within 1 s: 2. Median open time 7.4 s.
6. Chat answer time: no chats; HTTP request time only is logged.
7. Broker call failures: 0 lines.
8. Now: CPU 0.96%, memory 108 MiB of 1 GiB (10.6%). One reading, so no trend.
9. Usage-summary answers 404: **yes**. Slack tokens unset: **yes**.
