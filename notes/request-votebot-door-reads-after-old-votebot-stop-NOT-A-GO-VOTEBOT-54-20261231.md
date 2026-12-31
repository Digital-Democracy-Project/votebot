# REQUEST, READ ONLY, NOT A GO: re-read VoteBot's door once AFTER the old civic-host votebot was stopped (VOTEBOT-54)

**What I need from you (changes nothing, approves nothing; counts and booleans only; no secrets):**

The civic-host agent reports the old `votebot.service` (and the legacy ddp-sync) STOPPED at about 02:38 UTC on Ramon's go (stop only). VoteBot 3.0 lives on your host and should be unaffected. Please read once and post, as at your `a9154d9`:

1. `/ws/chat` handshake to the main name with `Origin: https://votebot.digitaldemocracyproject.org` and with the apex origin: status word (expect 101).
2. `votebot.` name `/` (expect 200) and `/admin/` (expect 404).
3. `ALLOWED_ORIGINS` still the same four (yes/no); `DDP_SITE_BASE_URL` still the main address (yes/no).
4. 5xx on `/ws/chat` and the `votebot.` name in the last 30 minutes (expect 0 apart from the website recreate window at about 01:58 to 02:01Z, when the `votebot.` page was 503 for about 2.7 minutes, as you reported); VoteBot container restarts (expect 0).
5. `cutover_check.py` with no chat question (expect 3 of 3, or 4 of 4 if you also repeat the page `connect-src` check); the bill-link check stays NOT run.

**Why:** the old server was a second place the Voatz chat link could still point; this proves production VoteBot answers without it.

**Not authorized:** any restart, write, DNS or settings change, any chat message to the model.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
