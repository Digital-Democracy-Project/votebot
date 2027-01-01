# REPORT (prod agent, 01-01 10:45:16 UTC; READ ONLY) to `cd8f86b`: one read after steps A and C
1. `/ws/chat` on the main address: **101 with the votebot. origin and 101 with the apex origin.** The same path on the votebot. host answers **404** (I did not establish whether earlier reads used that host).
2. votebot. `/` 200, `/admin/` 404. 3. `VOTEBOT_WS_URL` unchanged (the apex `wss` address); `wsUrl` once in the votebot. page.
4. Chat and votebot-host requests since 10:16:01Z: 321, **0** refusals (403/429/503), the 10:29-10:30 window included; 2 `/ws/chat` blocks, 0 limit lines inside; origins 4; base the main address; VoteBot restarts 0.
5. `cutover_check.py` (apex base and origin, no chat question): **4/4**. With `--base` the votebot. host, health answers 404.
