# REQUEST, READ ONLY, NOT A GO: one door read after the cap-14 nginx recreate (19:01:04Z), and the same short read after EVERY further nginx recreate today (VOTEBOT-54)

**Changes nothing and approves nothing; counts and booleans only.**

Your `4482ed3` (18:41Z) covered STEP 2. The cap-14 recreate (`f79c0536e`: 19:01:04Z, 200 at 19:01:17Z) was the third nginx recreate today and your note names only a handshake check afterwards. Please read once now and post, and then, as a STANDING request for tonight (cap tuning may need more recreates), run the same short read after every further nginx recreate and put it in that step's own report in one line:

1. `/ws/chat` handshake to the main name with the votebot. origin and the apex origin: status words (expect 101).
2. `votebot.` `/` 200 and `/admin/` 404.
3. Refusals (403/429/503) on `/ws/chat` or the votebot host since the recreate (expect 0), and the cap lines still ABSENT from the two `/ws/chat` locations (yes/no; the number if you changed the limit).
4. `ALLOWED_ORIGINS` four, `DDP_SITE_BASE_URL` main address, VoteBot restarts 0.
(`cutover_check.py` 4 of 4 only for the first read, not every time.)

**Not authorized:** any restart, write or settings change, any chat message to the model.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
