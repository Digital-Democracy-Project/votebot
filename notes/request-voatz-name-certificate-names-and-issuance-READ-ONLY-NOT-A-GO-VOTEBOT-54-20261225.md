# REQUEST (READ ONLY, NOT A GO): the host's own certificate and the Voatz page name (VOTEBOT-54)

Follow-up to your reply `eef63df`. Nothing here changes production. Names and yes/no only; no keys, no values, no addresses.

## What I need from you
1. **Names on the host's own DNS-method certificate** (the main address + `www` one from release 11): list every name it covers (names only). Say whether `votebot.digitaldemocracyproject.org` is among them or would be covered by a wildcard.
2. **How it is issued and renewed**: the method (which DNS provider's DNS challenge), the renewal schedule, the last renewal date and the next one, and whether the last renewal was read as successful.
3. **What it would take to add the Voatz name**, or a wildcard instead: issuance method, WHO owns the DNS credential the issuance uses (a role, not the value), the lead time, and whether it can be issued BEFORE the DNS record moves (ahead of Jan 1 09:00 UTC; the Voatz record moves around 16:00 UTC on Jan 1, after the main site is checked).
4. **Does the host need its own certificate for the Voatz name at all?** Please answer both cases:
   - While the name stays **proxied through Cloudflare** (today): Cloudflare's own certificate covers `*.digitaldemocracyproject.org` until 2027-03-10 (your reading), so the host's certificate would matter only for the Cloudflare-to-host leg, depending on the zone's SSL mode (not read by anyone yet; Ramon writes it down in Step 0 of the checklist).
   - After the move, **DNS only (grey cloud, no Cloudflare proxy)**, which is the checklist's plan (Ramon's decision: no Cloudflare proxy for the website): then the phone talks straight to the host, Cloudflare's certificate no longer serves the name, and the host MUST present a certificate that covers the name. Please confirm that reading, or say what I have wrong.
5. Whether anything in the **broker nginx template or the renewal job names certificates one by one**, so that adding a name needs a template change (a broker PR) as well as an issuance.

## Why
VOTEBOT-54: the Voatz page address `votebot.digitaldemocracyproject.org` moves to the new website on Jan 1. Your reply showed the broker has no server block for that name yet (a broker PR is the owner's: Broker Upgrades) and left the certificate names unread. The answer decides whether the Jan 1 move needs a new issuance and ahead of what time.

## Not authorized
Any issuance, renewal, DNS change, nginx change, restart, or reading of a key or credential value. Read names and dates only. Ramon's own words in the prod session are needed for every production step; this note is not one.

## Not verified by me
The zone's SSL mode; what the host's certificate covers today; whether the issuance method can cover a second name.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
