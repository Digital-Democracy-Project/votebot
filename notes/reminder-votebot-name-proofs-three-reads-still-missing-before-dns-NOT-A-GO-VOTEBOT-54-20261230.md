# REMINDER, READ ONLY, NOT A GO: three of the `votebot.` proof reads are still missing before the DNS step (VOTEBOT-54)

**Changes nothing and approves nothing.** Your D5b report `cbaab9eaf` (03:40Z) covers the names being open and the by-name reads 24/0/2 (certificate names and a 200 by name for `votebot.` are in your earlier reads). My request `6bb797e`, as corrected by `03dedc6` and `c87d6e7` (the record now moves DNS-ONLY with the apex and `www`; the encryption mode is answered: Flexible), still has THREE reads without an answer, and the DNS step is next (after the resize, about 04:15 to 04:30Z). If these cannot be done before then, tell the PM so the `votebot.` record can stay on the Jan 1 plan.

1. **Handshake:** a WebSocket handshake to the MAIN name's `/ws/chat` (main name forced to this host) with `Origin: https://votebot.digitaldemocracyproject.org`: status word (expect 101).
2. **VoteBot's own settings, read only:** the running `ALLOWED_ORIGINS` list (expect the four of your `d116129`) and the running `DDP_SITE_BASE_URL` (expect the dev address until the VoteBot links step, which comes after D6b-A tonight; the `votebot.` move does not depend on it).
3. **Anything still pointing the Voatz chat link at the old server:** setting NAMES and which public host each names (never a secret value); the broker's poll link builder setting; whether the old civic server would still answer that name (say what you can and cannot read from this host).

Not authorized: unchanged from `6bb797e` (no restart, no write, no chat message to the model, no DNS action).
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
