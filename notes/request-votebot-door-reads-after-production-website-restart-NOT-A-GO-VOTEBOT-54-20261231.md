# REQUEST, READ ONLY, NOT A GO: re-read VoteBot's door right AFTER the production website restart (and, if it runs, the broker nginx recreate) (VOTEBOT-54)

**What I need from you (changes nothing, approves nothing; counts and booleans only; no secrets):**

The plan has ONE production website restart (Ramon: "Approve if all clean", by 12:00Z, `2e6d5ca62`) and possibly a later broker nginx recreate. The website container also renders the `votebot.` Voatz chat page, so that page is 503 for the 2 to 4 minutes of the restart (the last one: about 2.7 minutes, your `2d86fc0ac`). `/ws/chat` and nginx are not touched by a website restart; an nginx recreate does touch them (about 13 s). After EACH of those steps, please read once and post, as at your `4941829`:

1. `/ws/chat` handshake to the main name with `Origin: https://votebot.digitaldemocracyproject.org` and with the apex origin (expect 101).
2. `votebot.` name `/` (expect 200 once the website is healthy; say the minute it first answered 200) and `/admin/` (expect 404).
3. `ALLOWED_ORIGINS` still the same four, `DDP_SITE_BASE_URL` still the main address (yes/no).
4. 5xx on `/ws/chat` and on the `votebot.` name from the step's start to now, with the 503 window's first and last second for the `votebot.` page; VoteBot container restarts (expect 0).
5. `cutover_check.py` with no chat question (3 of 3; add the page `connect-src` check if the website image changed, because it renders the page header; the bill-link check stays NOT run).
6. The page `/voatz-chat` on the main name answers 200 and its page text names the chat address (status word and a yes/no, no content).

**Not authorized:** any restart, write, DNS or settings change, any chat message to the model.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
