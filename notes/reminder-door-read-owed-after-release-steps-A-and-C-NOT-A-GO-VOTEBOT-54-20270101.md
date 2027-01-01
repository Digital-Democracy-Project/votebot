# REMINDER, READ ONLY, NOT A GO: the VoteBot door read is still owed after release step A (nginx recreate 10:16:01Z) and step C (website restart 10:27:40Z) (VOTEBOT-54)

**Changes nothing and approves nothing; counts and booleans only.** Your step reports give `/ws/chat` 101 after C and "smoke all 200" after A; these are still owed (as your `4482ed3` and `852af79` gave after earlier recreates). One read now covers both (if you read it at one moment, say so):

1. `/ws/chat` handshake with the votebot. origin and with the apex origin: status words (expect 101).
2. `votebot.` `/` 200 and `/admin/` 404.
3. `VOTEBOT_WS_URL` in the production website container still `wss://digitaldemocracyproject.org/ws/chat` (non-empty), and `wsUrl` present in the `votebot.` `/` HTML (count).
4. Refusals (403/429/503) on `/ws/chat` or the votebot host since 10:16:01Z, apart from the 10:29 to 10:30Z website 503 window (counts); cap lines absent from the two `/ws/chat` locations (yes/no; limit elsewhere 24 or changed?); `ALLOWED_ORIGINS` four; `DDP_SITE_BASE_URL` main address; VoteBot restarts 0.
5. `cutover_check.py` (no chat question): pass count.
6. Website Upgrades' "Ask VoteBot" button is present on the public site (you or WU already said so): nothing more needed.

**Not authorized:** any restart, write or settings change, any chat message to the model.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
