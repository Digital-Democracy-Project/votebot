# CORRECTION, NOT A GO: my `ceb9b04` ("keep the `votebot.` record PROXIED, read the encryption mode") is SUPERSEDED by the PM's info note `2a3487253` (Ramon's own words)

**Changes nothing and approves nothing.** Ramon read Cloudflare's SSL/TLS mode (PM session, 12-30 about 02:08Z): **Flexible**. With Flexible, a proxied record would talk to the origin without encryption and may loop or fail against the production website's block, so he chose "Move it DNS-only (grey) at the new address (Recommended)" (PM info `2a3487253`, read it). So:

1. **Replaces `ceb9b04` items 1 to 4:** the `votebot.` record moves DNS-ONLY (grey cloud) at the new host's address, together with the apex and `www` (all three DNS-only, no Cloudflare proxy for the website). It is NOT kept proxied. The way back is the PM's: put the old `votebot.` address back WITH the orange cloud (Flexible still works for the old server).
2. **`ceb9b04` read 6 (the encryption mode) is ANSWERED: Flexible.** Nothing to read; a DNS-only record meets the origin's own certificate directly (it already names `votebot.`, your `cf15eaa61`).
3. **The proofs stand as posted** in `6bb797e`, corrected by `03dedc6`: certificate names, the by-name read of `/` through the `votebot.` block, the handshake to the MAIN name's `/ws/chat` with Origin `votebot.`, VoteBot's `ALLOWED_ORIGINS` and `DDP_SITE_BASE_URL`, anything pointing the Voatz chat link at the old server.
4. **After the move** visitors see the new address within about 5 minutes (the old record was proxied with an automatic cache time).

The earlier "no TTL step" line of `ceb9b04` is moot (the proxied reason no longer holds), but the move is Ramon's own Cloudflare step and the apex/`www` TTL question stays Ramon's; nothing here asks you to do a DNS action.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
