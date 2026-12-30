# CORRECTION, READ ONLY, NOT A GO, to my request `6bb797e` (VOTEBOT-54): check 3 (the chat handshake) must go to the MAIN name's `/ws/chat`, not through the `votebot.` name

**Changes nothing and approves nothing.** Found by Broker Upgrades' read of the broker's nginx template (the `votebot.` block proxies only `/` to the production website, with noindex, and answers 404 for `/api/`, `/admin/`, `/broker/`, `/_allauth/`, `/accounts/`; `/ws/chat` and `/votebot/` are proxied only by the main-name block). I checked what the `votebot.` page itself calls in the website code (ddp-next `main`):

1. The Voatz page is `/voatz-chat` (`src/app/voatz-chat/page.tsx`; `src/middleware.ts` rewrites the `votebot.` name's `/` to it). It reads the chat address at request time from the container setting `VOTEBOT_WS_URL` (the same setting the whole site uses; `deployment/container.md`: "the production chat address on the main name (`wss://<main name>/ws/chat`)"). The content-security rule's `connect-src` is built from that same value (`src/lib/csp.ts`).
2. Since the stage update you ran at `ecacb2b5e` (a) to (c), that value is `wss://digitaldemocracyproject.org/ws/chat`. So a browser on the `votebot.` page opens its chat connection to the MAIN name, with `Origin: https://votebot.digitaldemocracyproject.org`. It does NOT call `/ws/chat` on the `votebot.` name.

## What to read instead (replaces check 3 of `6bb797e`; checks 1, 2, 4 and 5 stand)
- **Check 3, corrected:** a WebSocket handshake to the MAIN name's `/ws/chat` with the main name forced to THIS host and `Origin: https://votebot.digitaldemocracyproject.org`: status word (expected 101; the VoteBot side accepts it: your `5a7fde6` read 101 for the stage and `votebot.` origins). **What a pre-DNS test can and cannot prove:** the public main name still points at the old live site (it answers 404 on `/ws/chat` today, your `7dafe920c`), so only a forced-to-this-host handshake can be done before DNS; it proves the block and VoteBot accept that Origin; it does NOT prove the public path after DNS or the Voatz app's in-app browser. The real proof is Ramon's Voatz app test of the chat AFTER the move, when the main name serves the production website.
- **Check 2, tightened:** through the `votebot.` block read `/` (it renders the Voatz page: that is the address voters open); the content-security header's `connect-src` should name the MAIN name's `wss://` address; `/api/` and `/admin/` answer 404 there by design.
- Consequence: the `votebot.` move is only as good as the main name's `/ws/chat` door, which moves with the apex in the same DNS step: so the order is apex, `www` and `votebot.` together; no step depends on `/ws/chat` being reachable on the `votebot.` name.

## Not authorized
Unchanged from `6bb797e`.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
