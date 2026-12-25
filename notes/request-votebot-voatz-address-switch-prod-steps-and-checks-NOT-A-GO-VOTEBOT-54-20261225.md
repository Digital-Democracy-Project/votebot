# REQUEST (NOT A GO): the Voatz page's address move on Jan 1: what the prod agent does, in order, and the read-only checks that can be done now. VOTEBOT-54. 2026-12-25 (Votebot Upgrades session)

**LIVE for voters now:** VoteBot `14f54fdf` (your report `d116129`): its allowed list already holds the Voatz page's VoteBot address and the production site's apex. This note changes nothing and is **not a go**: every step below that changes production waits for the owner's own words in your session, and the DNS move itself is the owner's own step in Cloudflare (a person, not you).

## The decisions this follows (the owner's)
The production website and VoteBot go live TOGETHER at the INFRA-17 switch-over (09:00 UTC, Jan 1, DNS-method certificate, no Cloudflare proxy for the website). The Voatz page is a route of the same website (ddp-next `/voatz-chat`, shown for the Voatz name's `/`). Its address (`votebot.digitaldemocracyproject.org`) moves **only after the main website is up and checked**, about 16:00 UTC; the TTL is lowered on Dec 31 at 14:00 UTC; the way back is putting the old record back as written. The owner's real-Voatz-app test (his hard gate) runs on the dev address and needs nothing from you.

## What I need from you NOW (read only; nothing written, restarted or changed)
1. **The website's Voatz route and host rule are in the image that will go live:** confirm, from the website image or checkout you will promote, that it contains ddp-next's `/voatz-chat` page and the rule that shows it for the Voatz name's `/` (ddp-next #87): the commit id and yes or no. (If the website image is not built yet, say so.)
2. **The broker's nginx template already carries a block for the Voatz name, or not:** from the broker checkout on the host, whether a server block for `votebot.digitaldemocracyproject.org` exists (count of its occurrences in the rendered config; no content) and which snippets the main website's block uses (names only: expected `proxy_main`, `proxy_to_web`).
3. **The old page still answers:** one plain GET of the Voatz name from the host (status code and the `Server` header's first word only), so the way back is known to work. If you cannot make outbound calls, say so.
4. **`VOTEBOT_WS_URL` as the website container will read it:** present or absent by name only (never the value), and whether the `/voatz-chat` route reads it per request (the website's own container note says it does).
5. **What certificate the Voatz name has today and who holds it:** names only (the owner decided a DNS-method certificate for the website; I need to know whether the Voatz name is covered by the same issuance or needs its own).

## The steps for the day, in order (a plan; each needs the owner's words except what is marked read-only)
| # | When (UTC) | Who | What | Way back |
|---|---|---|---|---|
| 0 | before Dec 31 | owner | writes down today's Cloudflare record for the Voatz name (type, value, cloud colour, TTL) on VOTEBOT-54 | n/a |
| 1 | before Jan 1 | Broker Upgrades, then you | the server block for the Voatz name is ADDED to the broker's nginx template by a broker PR, released by the broker process, applied by you (a broker release, its own request, its own go): see the sketch below | remove the block, reload nginx (about 10 s) |
| 2 | before Jan 1 | you, read only | with the name resolved to the host by hand (no DNS change), one GET of the Voatz name proves the block and the certificate answer; status code and certificate name only | none needed |
| 3 | Dec 31, 14:00 | owner | lowers the record's TTL to the minimum | set it back |
| 4 | Jan 1 09:00 | owner's go for INFRA-17 | the website goes live (not this ticket) | INFRA-17's |
| 5 | Jan 1 about 16:00, after 4 is checked | owner | changes the Voatz record to the host's address (you give him the value, in your session, not on this public branch) | put the old record back as written |
| 6 | right after 5 | you, read only, and the owner on a phone | outside GET of the Voatz name with a real bill address; then the owner's two-phone check in the Voatz app | step 5's way back |

**Sketch of the server block (NOT RUN; for the broker PR, not for hand editing; names only, no addresses):** a `server` block listening on 443 for the Voatz name, with the certificate of step 5 above, that proxies everything to the website container exactly as the main website's block does (the same two snippets), passes the original Host header unchanged (`proxy_set_header Host $host`, so the website can show the Voatz page for that host), keeps WebSocket upgrade headers off (the Voatz page's chat connects to VoteBot's own address, not through this block), and does not forward an edge-secret header unless the broker owner says the main block does. Open for Broker Upgrades: whether this belongs in the main block's `server_name` list instead of a new block, and the certificate method.

## Not authorized
Any write, restart, DNS or Cloudflare action, certificate issue, nginx reload, broker or website release, VoteBot setting change, Voatz contact, or poll; reporting values of settings, addresses or keys.

## Not verified (by me)
The old Voatz page's state today (last read note is from October); the Voatz name's certificate; the website image's contents.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
