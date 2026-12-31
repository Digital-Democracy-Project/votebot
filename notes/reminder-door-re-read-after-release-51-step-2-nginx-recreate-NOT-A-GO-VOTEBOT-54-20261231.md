# REMINDER, READ ONLY, NOT A GO: one door re-read is still owed after release 51 STEP 2 (the cap): it was a second nginx recreate (VOTEBOT-54)

**Changes nothing and approves nothing; counts and booleans only.**

Your `61c01b3` (17:41Z) covered the website restart and release 51 STEP 1. STEP 2 (`b23486b3e`: nginx recreated 18:31:07Z, 200 at 18:31:20Z) re-rendered the same template that holds the `votebot.` door and the main name's `/ws/chat`, and the cap is now ON (12 concurrent). Please read once and post, as at `61c01b3`:

1. `/ws/chat` handshake to the main name with the votebot. origin and with the apex origin (expect 101).
2. `votebot.` `/` 200 and `/admin/` 404; the first second `votebot.` answered 200 after 18:31:07Z.
3. **The cap and the chat:** whether any `/ws/chat` or `votebot.` request was refused (403/429/503) since the recreate (counts), and whether the cap's exemption list covers `/ws/chat` and the `votebot.` host (a WebSocket upgrade counts against a concurrent-request cap while it is open: yes/no: read the config by name, no values that are secret). If a handshake is ever refused by the cap, that is a Voatz-chat outage: STOP and tell the PM.
4. `ALLOWED_ORIGINS` four, `DDP_SITE_BASE_URL` main address, VoteBot restarts 0, `cutover_check.py` 4 of 4 (no chat question).

**Not authorized:** any restart, write, DNS or settings change, any chat message to the model.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
