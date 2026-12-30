# Checklist: move the Voatz chat page to the new website (VOTEBOT-54), January 1st

First written 2026-10-29; brought up to date 2026-12-25 (the plan changed on 2026-11-17 and again in December). Plain steps, the owner of each, and the way back for each.

**Owner words used below.** **Ramon** (does it himself), **prod agent** (the production agent, asked through the PM; no one else touches production), **Broker Upgrades** (a change in the broker repo, released by the broker's own release process), **VoteBot** (this repo), **DONE / OPEN** (state today, 2026-12-25). Nothing in this file is a production step run by the author of the file.

**About the addresses in this file.** This repo is public, so machine addresses are not written here. Only the public names `votebot.digitaldemocracyproject.org` and `digitaldemocracyproject.org` appear. Real values (the broker host's public address, the old server's address) are in the production agent's notes. (Git history keeps older versions of this file; changing an address that matters is the owner's decision.)

## Two different addresses: what does NOT move and what does

| | What it is | What happens to it |
|---|---|---|
| **THE PAGE ADDRESS** | What the Voatz app opens: `https://votebot.digitaldemocracyproject.org` | **UNCHANGED for voters.** On January 1st only the Cloudflare record behind it changes (Step 5, Ramon's step). The name stays the same. |
| **THE CHAT SERVER** | What the page's chat connects to, a different thing. It is set by `VOTEBOT_WS_URL`. | **THIS is what moves later**: from the `mapapp.digitaldemocracyproject.org` name (being retired) to the website's own host, for the Voatz page and the main website **together**. It is **not** part of the January 1st DNS step. |

**Decided 2026-12-25 (Ramon, pop-up in the PM session, recorded on VOTEBOT-54): option 1, "Same chat server as the main website".** The Voatz page uses the same chat server as the main website, the one setting `VOTEBOT_WS_URL`. On January 1st that is still the `mapapp` name; the website-host move (PLAN-cicd section 8, INFRA-29; the plan allows the name until about January 21st, 2027) then moves both pages together. That later move is a separate change of the chat server's host; the January 1st app test does not cover it. Nothing to build for it. The DNS move (Step 5) is **not blocked** by it. One consequence: the real Voatz-app test must be **repeated on January 1st on the production chat server in use that day**, because the dev-address test (Step 1) uses the dev chat server.

## What this does, in four lines

Voters open `https://votebot.digitaldemocracyproject.org/?ddp_url=<a bill's page>` from a Voatz poll, in the phone's built-in browser. Today that page address is the old page on the old server (VoteBot 2.0). On January 1st it becomes the new website's page `/voatz-chat` (ddp-next #87): the chat opens by itself on that bill. The page address and the link form do not change. Decisions (Ramon): the switchover is January 1st with only VoteBot 3.0 addresses (every poll expires at the end of the year); the new React page only; the website and VoteBot go live together at the main switch-over (INFRA-17), 09:00 UTC on January 1st, with the certificate proved through DNS and **no Cloudflare proxy for the website's own names (the apex and `www`)**. The `votebot.` record is different and **stays proxied** (see the decision below).

**Decided 2026-12-30 (Ramon, PM relay): the `votebot.` record stays PROXIED and moves with the apex and `www`.** The saved Cloudflare zone export (2026-12-29) shows `votebot.digitaldemocracyproject.org` as an **A record, proxied (orange cloud), automatic TTL**. It moves in the **same DNS step as the apex and `www`** (the night before January 1st) **if the prod agent proves the five checks** (prod notes on `notes/ops-handoff`, `6bb797e`, corrected by `03dedc6` and `ceb9b04`); otherwise January 1st as before (a later date, not a waiver: the checks must still pass first). There is **no TTL step** for this record (a proxied record's TTL cannot be set and is not needed). Keep it **proxied**: change **only its target** to the production host's address (from the prod agent, not written here); do **not** switch it to DNS only. The old target written down in Step 0 is the way back (usually seconds). Cloudflare's SSL/TLS encryption mode must accept the origin certificate (Full or Full (strict)); Ramon looks and tells the prod agent. The page's chat calls the **main** name's `/ws/chat` with the Origin `https://votebot.digitaldemocracyproject.org` (ddp-next `src/app/voatz-chat/page.tsx`, `VOTEBOT_WS_URL`). The `votebot.` block of the broker's nginx proxies only `/` (noindex) and answers 404 for `/api/`, `/admin/`, `/broker/`, `/_allauth/` and `/accounts/`.

## What changed since 2026-10-29 (what is true now)

| Before | Now |
|---|---|
| The website behind the Voatz page address would be the dev site's host, reached through the old front server | On January 1st the website is the stage site on the production broker host (ddp-next as a container), and **the broker host's own nginx is the front door**. Nobody edits a front server by hand. The Voatz name's server block is a template change in the broker repo (**Broker Upgrades**), released by the broker process and applied by the **prod agent**. |
| Certificate by `certbot --nginx` after DNS moves, with a warning window | Certificate proved through a Cloudflare DNS entry, so it can be issued **before** DNS moves: no warning window (**prod agent**). **DONE 2026-12-25 22:09 UTC** (prod report cf15eaa61): a real certificate for the apex, `www` and the Voatz name, installed (notAfter 2027-03-25); a plain request to the Voatz name shows no certificate warning. |
| Record A to the front server, grey cloud | Record stays an **A record, proxied (orange cloud)**, as the zone export shows today; only its target changes, to the broker host's public address (from the prod agent). Ramon's decision of 2026-12-30: keep it proxied. The old target is written down in Step 0 as the way back. |
| `ALLOWED_ORIGINS` needs the Voatz page address (to do) | **DONE.** VoteBot 14f54fdf is live (production d116129, 2026-12-21) with exactly four origins: dev, stage, `https://votebot.digitaldemocracyproject.org` and `https://digitaldemocracyproject.org` (VOTEBOT-14). |
| `DDP_SITE_BASE_URL` not mentioned | VOTEBOT-124 (#141, merged) sets it to `https://digitaldemocracyproject.org` in `infrastructure/docker/prod.env.defaults`. **It reaches production only at the day-of render and restart** (runbook 3.3 and 3.5); a request for it is with the VoteBot notes (64a37e6). Until then the running container still has the old value. |
| `VOTEBOT_WS_URL` set in a Mac `.env.local` | For production it is the host's container setting; the **prod agent** checks it by name only, never printing a value |
| The chat connects straight to `wss://mapapp.digitaldemocracyproject.org` | **DECIDED 2026-12-25: same chat server as the main website.** On January 1st the chat server is still the `mapapp` name, the same one the main website uses. It moves later, with the main website, to the website's own host (PLAN-cicd section 8, INFRA-29; the name is allowed until about January 21st); both pages move together. Not a Step 5 blocker. That the website's host really serves the chat paths is **not verified for production**; do not guess the new value, and do not point `VOTEBOT_WS_URL` at a name that will not exist. |
| Test in the Voatz app mid-December | Still the hard gate; can run **now** on the dev page address (the dev site is on the allowed list). It uses the dev **chat server**, so it must be **repeated on January 1st** with the real page address on the production chat server in use that day (Step 5). |

## Who does what

| Step | What | Owner | State |
|---|---|---|---|
| 0 | Write down today's Cloudflare setting of the record (type, old target, cloud, SSL mode) | Ramon | OPEN (the zone export already shows: A, proxied, automatic TTL) |
| 1 | Test in the real Voatz app, iPhone and Android | Ramon (needs a Voatz test poll) | OPEN, can run now |
| 2 | Allowed addresses on production VoteBot | VoteBot, prod agent | DONE (14f54fdf live 2026-12-21); `DDP_SITE_BASE_URL` render and restart: OPEN, prod agent, on the day |
| 3a | The server block for the Voatz name in the broker's nginx template | Broker Upgrades (broker repo, released by the broker process) | DONE: BROKER-972 (ddp-broker-py #1258), live since 2026-12-25 22:05 UTC (prod report a1a8a3987, release 23 part A) |
| 3b | Apply the release; certificate for the name issued ahead of DNS | prod agent | DONE 2026-12-25: release applied (a1a8a3987); real certificate for the apex, `www` and the Voatz name issued and installed 22:09 UTC, notAfter 2027-03-25 (prod report cf15eaa61) |
| 3c | `VOTEBOT_WS_URL` (the chat server) read by name; same setting as the main website | prod agent | DECIDED 2026-12-25 (option 1); check by name only: OPEN |
| 3d | Read-only check from outside that the block answers | prod agent | PARTLY DONE: report a1a8a3987 read 200 on `/` (VoteBot page title) and 404 on `/api/status/`, `/admin/`, `/accounts/login/`; a fresh read-back just before January 1st: OPEN, prod agent |
| 4 | ~~Lower the record's TTL~~ | none | MOOT for `votebot.` (proxied, TTL not settable and not needed) |
| 5 | Move the record's target, in the same DNS step as the apex and `www` if the prod agent proves the five checks, otherwise about 16:00 UTC January 1st after the main site is up and checked | Ramon; prod agent on standby | OPEN |
| 6 | The way back | Ramon | ready, never used |

## When

* **Now to December 29th:** steps 0, 1, 3a to 3d (nothing is visible to voters). Ask the PM to send the production requests by December 29th.
* **Step 4 (lowering the TTL) is moot for `votebot.`:** the record is proxied, so there is nothing to lower.
* **January 1st, 09:00 UTC:** the main switch-over (INFRA-17): website and VoteBot together. This checklist does not run it.
* **Step 5 moves with the apex and `www` in the same DNS step, if the prod agent proves the five checks (notes `6bb797e`, `03dedc6`, `ceb9b04`); otherwise January 1st as before, about 16:00 UTC, only after the main site is up and checked.** If INFRA-17's runbook names a different quiet hour, use that and start an hour after the main-address checks are green.
* Do not send any poll carrying the VoteBot link from the broker's new builder (BROKER-334) before step 5 is done and verified.
* The `mapapp` chat-server name must not be removed before both pages' chat server has moved together (INFRA-29; the plan allows it until about January 21st).

## Step 0. Write down today's setting (Ramon, 5 minutes)

In Cloudflare, open the DNS record for `votebot.digitaldemocracyproject.org` and write down: type, value (the old target), cloud, and the zone's SSL/TLS encryption mode. Paste it into VOTEBOT-54 (no secrets). The zone export of 2026-12-29 shows an **A record, proxied (orange cloud), automatic TTL**; confirm it still reads that way. The record **stays proxied**. The SSL/TLS mode must be **Full or Full (strict)** so Cloudflare accepts the origin certificate: Ramon looks and tells the prod agent.

* Check: the comment on VOTEBOT-54 has all values.
* Way back: nothing changed yet. This note is the way back for every later step.

## Step 1. Test the page in the real Voatz app (Ramon, can run now)

The page works on any address of the new website at `/voatz-chat`, so test before touching DNS (this uses the dev page address and the dev chat server; it is repeated on January 1st, Step 5):

1. In a Voatz **test** event (the test precinct), set a link to
   `https://dev.digitaldemocracyproject.org/voatz-chat?ddp_url=https://dev.digitaldemocracyproject.org/bill/FL/2026E/HB%205601E`
   (First check the bill page opens in a normal browser on the dev site; if that bill has gone, ask the PM for another real one. If Voatz refuses a link to that host, run this step after step 5 with the real `votebot.` page address, before the first real poll.)
2. Open it from the app on **an iPhone and an Android phone** (Wi-Fi off for one of the two runs). Check each of these:
   - the page opens inside the app, not in Safari or Chrome (failure: blank for more than 10 seconds, certificate warning);
   - within 5 seconds the chat opens by itself and says it can answer about **HB 5601E** (failure: the website's home page, a "general questions" chat, "Offline" or "Error");
   - type "What does this bill do?": an answer streams in and finishes (failure: "Error: Sorry, I encountered an error", nothing for 30 seconds; a "temporarily unavailable" notice is VoteBot's own limit, not the test);
   - the three quick buttons (Summary, Pros and cons, Status and votes) appear and at least one works;
   - the chat fills the screen, the keyboard does not hide the text box, turning the phone sideways still works;
   - close the chat (X): the landing page with a button shows; reopen it;
   - close the pop-up, tap the link again: a fresh chat starts with no error.
3. Screenshot the chat opening, the answer and the quick buttons. Write phone model, system version, Voatz app version and pass or fail per check on VOTEBOT-54. **This is the hard gate: if any check fails, stop and tell the VoteBot agent.**

* Way back: nothing in production changed.

## Step 2. Allowed page addresses on production VoteBot (DONE; one part OPEN)

DONE: production VoteBot 14f54fdf allows exactly four origins, the Voatz address and the production apex among them. The line is in `infrastructure/docker/prod.env.defaults`:

```
ALLOWED_ORIGINS=["https://dev.digitaldemocracyproject.org","https://stage.digitaldemocracyproject.org","https://votebot.digitaldemocracyproject.org","https://digitaldemocracyproject.org"]
```

The page calls two things on VoteBot from the browser (`/votebot/v1/content/resolve` and `/votebot/v1/features`), and VoteBot answers only page addresses on this list. A read-only check (safe from any machine; `<chat host>` is the chat server's public host today, the `mapapp` name, see the two-addresses box above):

```
python scripts/cutover_check.py --base https://<chat host> --origin https://votebot.digitaldemocracyproject.org
```

Expect PASS for the allowed origin and a refusal for a made-up one. (Or: `curl -s -D - -o /dev/null -H 'Origin: https://votebot.digitaldemocracyproject.org' https://<chat host>/votebot/v1/features | grep -i access-control-allow-origin` shows that origin back.)

OPEN (prod agent, on the day): `DDP_SITE_BASE_URL=https://digitaldemocracyproject.org` (VOTEBOT-124, merged in #141) takes effect only when `infrastructure/render-env.sh` is run and the container restarted (runbook 3.3 and 3.5). Do it with the main switch-over, not earlier: answers would otherwise link to the production apex before the site is live.

* Way back: revert the PR line, re-render, restart (runbook 3.3 and 3.5). An extra allowed address is harmless.

## Step 3. The server block, certificate and checks (before DNS moves)

**Not Ramon's step and not done by hand.** The broker host's nginx is built from the broker repo's template (`infra/nginx/templates/default.conf.template`, in `ddp-broker-py`). Adding the Voatz name is a template change there (**Broker Upgrades**), released by the broker's release process, and applied by the **prod agent**. Nobody edits the live front server by hand.

**3a. Broker Upgrades: the server block.** What the block must do (the broker owner writes the exact text; it follows the stage block in the template):

* public, no VPN rule (Voatz phones come from anywhere); its own certificate;
* pass the original Host through (`proxy_set_header Host $host;`): the website shows the Voatz page only when it sees this exact Host (`src/middleware.ts`, `VOATZ_CHAT_HOST` in ddp-next). Without it every visit gets the normal home page;
* no sign-in, no `/api/`, no `/admin/` on this name (answer 404);
* port 80 redirects to https if the other public names do the same;
* whether it sends the website's edge secret (`X-DDP-Edge`, NEXT-253) like the main address is the broker owner's decision. Open question, not guessed here.

If INFRA-17 adds this name to the main address's public block instead, no separate block is needed.

**3b. Prod agent: apply and certificate.** Apply the released template; the certificate for the name is issued through the Cloudflare DNS method, ahead of DNS. **Done 2026-12-25 (prod report cf15eaa61):** the method was extended to this name as an extra name on the main-name certificate (apex, `www` and the Voatz name; notAfter 2027-03-25).

**3c. `VOTEBOT_WS_URL` (the chat server): DECIDED 2026-12-25, option 1.** The Voatz page uses the same chat server as the main website, the one setting `VOTEBOT_WS_URL`; on January 1st that is still the `mapapp` name, and it moves with the main website to the website's own host later (PLAN-cicd section 8, INFRA-29), both pages together. Nothing to build. The prod agent only checks that the setting exists, by name (never print values), and that the chat server answers (the `cutover_check.py` line in Step 2); the page reads it on each request, and the `ddp_url` resolve calls use the same server. **This does not block Step 5**, nor the main switch-over at 09:00 UTC.

**3d. Prod agent: read-only checks before DNS moves** (from the broker host, resolving the name locally):

```
curl -s --resolve votebot.digitaldemocracyproject.org:443:127.0.0.1 'https://votebot.digitaldemocracyproject.org/?ddp_url=x' | grep -o '<title>[^<]*</title>'
curl -s --resolve votebot.digitaldemocracyproject.org:443:127.0.0.1 'https://votebot.digitaldemocracyproject.org/?ddp_url=x' | grep -c '/_next/'
curl -s -o /dev/null -w '%{http_code}\n' --resolve votebot.digitaldemocracyproject.org:443:127.0.0.1 https://votebot.digitaldemocracyproject.org/admin/
```

Expect the title `VoteBot | Digital Democracy Project`, a `/_next/` count above 0 (the old page has `./dist/ddp-chat.min.js` and no `/_next/`), and `404` for `/admin/`. The certificate served for the name must be this name's own, not the stage name's.

* Way back: remove the Voatz block (revert the template change through the broker release process) and reload nginx. Nothing points at it yet, so no voter is affected.

## Step 4. Lower the TTL: NOT NEEDED for `votebot.`

Moot. The `votebot.` record is proxied (orange cloud) and a proxied record's TTL cannot be set; it is automatic and not needed, because Cloudflare answers for the name and the change usually takes effect within seconds. Do nothing here. (The apex and `www` have their own steps in the main switch-over runbook.)

## Step 5. Move the page address's record (Ramon; prod agent on standby)

**When:** in the same DNS step as the apex and `www`, if the prod agent has proved the five checks (notes `6bb797e`, `03dedc6`, `ceb9b04`); otherwise January 1st, about 16:00 UTC, as before (the five checks still apply; the later date does not waive them). **Start only when both hold:** the main website address is up and checked (the Voatz page is the same website); and the step 1 hard gate has passed (or Voatz refused the dev link and step 1 is deferred to step 5). The chat server (3c) is decided and does not block this step. The record will point at the broker host's public address, which the prod agent gives Ramon (not written in any repo). Only the record behind the page address changes; the page address itself stays the same.

1. Change the record for `votebot.digitaldemocracyproject.org`: only its **target**, to the address the prod agent gives. It stays an **A record, proxied (orange cloud)**; do not switch it to DNS only and do not touch the TTL. Check first that Cloudflare's SSL/TLS encryption mode is Full or Full (strict). Wait a minute or two (a proxied name answers with Cloudflare's addresses, so `dig` will not show the new target; use the checks below).
2. **Verify** from any machine (or the prod agent, read-only, from outside):
   ```
   curl -s 'https://votebot.digitaldemocracyproject.org/?ddp_url=x' | grep -c '/_next/'     # above 0: the new page
   curl -s -o /dev/null -w '%{http_code}\n' https://votebot.digitaldemocracyproject.org/admin/   # 404, not a Django page
   ```
3. On a phone (mobile data if you can), open `https://votebot.digitaldemocracyproject.org/?ddp_url=<a real current bill page on the production website>` (ask the PM for one that exists on January 1st): the new look, and the chat opens by itself on that bill. Then once in the Voatz app (step 1's checks, steps 1 to 4, with the real page address). **This repeats the Step 1 test on the production chat server in use that day**, since the dev test used the dev chat server. Write the result on VOTEBOT-54. The prod agent reads the logs for errors.
4. If the chat answer fails only on the real page address, the allowed-origins release is not the cause (it is live): tell the PM first (look first at the chat server, `VOTEBOT_WS_URL`, 3c), do not change DNS again.
5. Only now: BROKER-334 may ship (polls with the VoteBot link); VOTEBOT-70 (delete the old widget from the repo) is unblocked.

## Step 6. The way back (Ramon, 5 minutes; if anything in step 5 fails)

1. In Cloudflare, set the record's target back to **exactly the old target you wrote in step 0** (it stays proxied). Because it is proxied, it usually takes effect within seconds; confirm with the checks in step 5.
2. The old page keeps running on the old server, frozen on the branch `legacy-webflow`, until the new page is accepted. **Whether it still runs today is not verified** (last read in October). Do not turn the old server off at launch before the Voatz page is accepted: it also holds the main site's old chat. If a stale copy shows, purge Cloudflare's cache for that address.
3. Leave the new server block in place (nothing points at it) and write what failed on VOTEBOT-54.

## After it is done

Close VOTEBOT-54 with the step 1 and step 5 results (the step 5 app test is the one on the production chat server in use that day). Unblocked by it: BROKER-334, VOTEBOT-70 (then the chat widget epic VOTEBOT-65 can close).

## Open items (not verified)

* Cloudflare's SSL/TLS encryption mode for the zone (must be Full or Full (strict)); Ramon looks and tells the prod agent. The record itself is read from the zone export: A, proxied, automatic TTL.
* The broker host's public address (the prod agent gives it to Ramon; not written in any repo).
* `VOTEBOT_WS_URL` in production (the chat server) and that the website's host serves the chat paths when both pages move together (PLAN-cicd section 8, INFRA-29; not verified for production). Option 1 is decided; this value is not read.
* Whether the old server's page still runs.
* Whether Voatz accepts a test-poll link to the dev host, and any restriction in its in-app browser.
* The exact quiet hour for the main switch-over (INFRA-17 runbook).
* Steps 3a and 3b are done on the broker host (prod reports a1a8a3987 and cf15eaa61, 2026-12-25); no step has been run in Cloudflare or in the Voatz app.

## Evidence for the facts above

The route and its host rule: ddp-next #87 (`src/middleware.ts`, `src/app/voatz-chat/`, `docs/primitives.md`); the allowed-origins and base-URL lines: `infrastructure/docker/prod.env.defaults` and `docs/RUNBOOK-civic-host-ddp-next.md` 4.1; the decisions and plan: VOTEBOT-54 comments and description, the plan note of 2026-12-20, ddp-infra PLAN-cicd (sections 7 and 8) and INFRA-17; the server-block pattern: the stage block in the broker repo's nginx template.
