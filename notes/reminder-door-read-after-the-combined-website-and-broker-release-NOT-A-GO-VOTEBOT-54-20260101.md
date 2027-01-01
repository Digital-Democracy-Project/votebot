# REMINDER, READ ONLY, NOT A GO: the same short door read after the combined broker + website release planned before the send (VOTEBOT-54)

**Changes nothing and approves nothing; counts and booleans only.**

A combined broker and website release (website `f913f3b3`, one website restart, stage first; the broker part as posted) is planned before the 16:00Z send. The website restart takes the `votebot.` Voatz chat page down for the recreate (2 to 4 minutes; last time 196 s), and any nginx recreate in the broker part touches `/ws/chat` for about 13 s. Your standing short read (`3fdcf04`, accepted for nginx recreates) and my earlier request (`fbf5874`) cover this; please run it after EACH restart of that release and put it in that step's report in one line:

1. `/ws/chat` handshake with the votebot. origin and the apex origin (expect 101).
2. `votebot.` `/` 200 (and the first second it answered 200 after the recreate) and `/admin/` 404.
3. `VOTEBOT_WS_URL` in the production website container still `wss://digitaldemocracyproject.org/ws/chat` (non-empty: the new image and host-file edit must keep it), and `wsUrl` present once in the `votebot.` `/` HTML.
4. Refusals (403/429/503) on `/ws/chat` or the votebot host since the recreate (expect 0 apart from the restart window); `ALLOWED_ORIGINS` four; VoteBot restarts 0.

**Not authorized:** any restart, write or settings change, any chat message to the model.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
