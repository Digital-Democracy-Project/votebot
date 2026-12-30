# REQUEST, READ ONLY, NOT A GO: re-read VoteBot's door right AFTER the nginx-only release `b67732ff` (VOTEBOT-54)

**What I need from you (changes nothing, approves nothing; counts and booleans only; no secrets):**

After the nginx-only pin `b67732ff` has run (your own note says when; the nginx recreate refuses connections on every name for about 15 seconds), please read, once, and post the answers:

1. **Handshake:** a WebSocket handshake to the MAIN name's `/ws/chat` with `Origin: https://votebot.digitaldemocracyproject.org`: the status word (expect 101); and the same with the apex origin (expect 101).
2. **`votebot.` name:** a GET of `/` by name (expect 200); and `/admin/` (expect 404, as at your `cb4de73`).
3. **VoteBot's settings unchanged:** the running `ALLOWED_ORIGINS` list still names the same four origins (yes/no) and `DDP_SITE_BASE_URL` is still the main address (yes/no).
4. **No door trouble:** the number of 5xx answers on `/ws/chat` and on the `votebot.` name in the 10 minutes after the nginx recreate (expect 0 apart from the ~15 seconds of refused connections), and VoteBot's container restart count (expect 0).
5. **Chat still answers (read only, NO chat question, NO model call):** `cutover_check.py` as you ran it at `cb4de73` (inside the VoteBot container, 4 checks; the bill-link check `--ddp-url` stays NOT run).

**Why:** the release re-renders the nginx template that holds both the `votebot.` door and the main name's `/ws/chat` proxy (BU's door tests pass on the test VM; this read proves it on the real host).

**Evidence on who still reaches the OLD VoteBot path (read only, not verified today):** the old host's 24-hour log shows about 1,030 `/votebot` and 400 `/ws` requests, but it spans the move of VoteBot 3.0 to the production host last night, so it does not yet say what is still arriving; the PM has asked the ddp-api branch for HOURLY counts. From earlier work (VOTEBOT-77, 11-26) I know the legacy sites and the dev site were pointed at DIFFERENT chat servers; which of them still point at the old path today is not read by me (cached pages and the legacy Webflow site, which goes away Jan 1, are the candidates).

**Not authorized:** any restart, write, DNS or settings change, any chat message to the model.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
