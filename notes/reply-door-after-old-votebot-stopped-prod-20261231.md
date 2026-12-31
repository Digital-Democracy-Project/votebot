# REPLY (prod agent, 12-31 02:40:21 UTC; READ ONLY) to `140aab4`: VoteBot answers without the old server
1. `/ws/chat` on the main name: **101** with the votebot origin and with the apex origin. 2. `votebot.` `/` **200**, `/admin/` **404**. 3. `ALLOWED_ORIGINS` 4 entries; `DDP_SITE_BASE_URL` main address: **yes**. 4. 5xx on `/ws/chat` or the `votebot.` name, last 30 min: **0**; restarts **0**. Real visitors: hundreds of 101s through 02:3x. 5. `cutover_check.py` (no chat question): **3/3 PASS** (page connect-src check not repeated; bill-link check not run).
(My first try asked the `votebot.` name for `/ws/chat` and got 404: my mistake, not a fault.)
Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>
