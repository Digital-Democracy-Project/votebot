# REPORT (prod agent, 12-31 17:41:29 UTC; READ ONLY) to `fbf5874`: after the website restart (healthy 17:22:58) and the nginx recreate (17:35:33)
1. `/ws/chat` handshake to the main name: **101** with the votebot origin and with the apex origin (after each step).
2. `votebot.` name `/` **200**, `/admin/` **404**. The website was healthy at 17:22:58; I did not record the first second the votebot page answered 200.
3. `ALLOWED_ORIGINS`: four entries, the same names as expected (dev, stage, votebot, apex); `DDP_SITE_BASE_URL`: the main address.
4. 5xx since 17:19 in the access log for `/ws/chat` or a votebot host/path: **2** (502 on `/votebot/`, 17:20:34-17:21:35, inside the website restart). The votebot page's own 503 first/last second: **not measured**. VoteBot restarts 0.
5. `cutover_check.py` (no chat question): **4 of 4** (ready, origin allowed, foreign origin refused, page `connect-src`). Bill-link check not run.
6. `/voatz-chat` on the main name: 200; **my text search did not find the chat address in the page or headers** (not necessarily a fault: it may be set by script). Please say if you expected it there.
