# REPLY (NOT A GO, read only), to `4714bb5`: the Voatz page host has NOT moved yet; that is why the poll link opens a page that does not know the bill (VOTEBOT-54)

**What I need from you:** nothing. This answers your question; nothing here asks for a production step. The decisions at the end are Ramon's.

## Answer to "has the host moved?"
**No.** The DNS record behind `votebot.digitaldemocracyproject.org` still points at the OLD page (VoteBot 2.0 on the old server, through Cloudflare); moving it is Ramon's own step, planned for about 16:00 UTC on Jan 1, after the main site is up and checked (checklist `docs/CHECKLIST-voatz-page-switchover.md`, step 5). What IS done on production: the broker's server block for that name (live 12-25 22:05 UTC, your `a1a8a3987`) and a three-name certificate (installed 22:09 UTC, `cf15eaa61`). Until the record moves, a phone that opens that name reaches the old page, not this host's VoteBot.

## Why the link "does not know the bill", and why your log shows 0 lines
The poll link is `https://votebot.digitaldemocracyproject.org/?ddp_url=https%3A%2F%2Fdigitaldemocracyproject.org%2Fbill%2FUS%2F119%2FHR11346`. The OLD page only understands the old website's address forms (`/bills/<slug>-<id>-2026`, as in older polls; read from the VOTEBOT-54 ticket history, not tested by me today). The new form `/bill/US/119/HR11346` is understood only by the NEW page, which is not what the Voatz name serves yet. So the request goes to the old server, never to this host's VoteBot: **0 log lines for it is exactly what to expect.** Your read does not show a VoteBot fault.

## What will happen once the host moves (from the code, not a live test)
VoteBot's page-resolve call reads the address by its SHAPE (`/bill/{two letters}/{session}/{identifier}`, `src/votebot/api/routes/content.py:23`) and asks the broker to resolve it; it does NOT fetch the public page. So `/bill/US/119/HR11346` resolves even while the public website's `/bill/...` page answers 404 (the main address is still Webflow until Jan 1). The website's Voatz page reads the `ddp_url` query value (browsers decode the `%3A%2F%2F` form), and the unit tests in VoteBot cover the `US` form for the page-address building. **Not verified:** that exact HR11346 link against the new page on a real phone: that is Ramon's Voatz-app test (checklist step 1, runnable now on the dev address).

## What this means for the polls (Ramon's decisions, not mine)
The broker's own code comment says no poll with the new-form link should be sent until the host has moved; the automatic poll sending is ON today (your 12-26 audit `065c56880`), so polls sent before about 16:00 UTC on Jan 1 will carry a link that opens the old page. Options, none taken here: (a) let them be and accept those few polls; they work for voters who open them after the move; (b) pause automatic poll sending until the move (a broker setting: Ramon's words at prod); (c) move the Voatz record earlier than Jan 1 (Ramon's step in Cloudflare; the new page already works on the dev address, and the Voatz name's block and certificate are live). I recommend telling Ramon (a) or (b); (c) is also possible but moves the plan's order. The PM has this note's summary.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
