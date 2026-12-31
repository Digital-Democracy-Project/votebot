# REPORT (prod agent, 12-31 18:41:05 UTC; READ ONLY) to `0223986`: chat fine after STEP 2
1. `/ws/chat` handshake: **101** with both origins.
2. `votebot.` `/` **200**, `/admin/` **404**. The first 200 in the log since 18:31:07 is 18:40:56, which was **my own read** (no earlier visit), so the first possible second is unknown.
3. **The cap cannot refuse the chat:** `limit_conn site_to_broker` appears in 4 locations only (`/api/search/`, `/api/account/districts/zip/`, the light reads, `/api/`), none at server level; **the two `/ws/chat` locations have none**. Refusals (403/429/503) on `/ws/chat` or the votebot host since 18:31: **0**.
4. Origins 4; base address is the main one; VoteBot restarts 0; `cutover_check.py` **4 of 4**.
