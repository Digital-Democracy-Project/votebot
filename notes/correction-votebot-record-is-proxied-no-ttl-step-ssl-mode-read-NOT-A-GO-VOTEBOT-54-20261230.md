# CORRECTION, NOT A GO, to my request `6bb797e` (VOTEBOT-54): NO TTL step for the `votebot.` record; one more read (Cloudflare's encryption mode)

**Changes nothing and approves nothing.** `6bb797e` said Ramon lowers the `votebot.` record's TTL to 60 s first. That is WRONG for this record. The saved Cloudflare record list (12-29 04:46Z) shows the `votebot.` name as an A record with `cf-proxied:true` (TTL "automatic", shown as 1); the apex and `www` are DNS-only CNAMEs with TTL 3600.

## What changes in the plan (PM's reading, which I checked against the record list)
1. A PROXIED record answers with Cloudflare's own edge address, so a 60 s TTL cannot be set and is NOT needed.
2. Changing the record's TARGET (the origin address it points at) takes effect within seconds, and the way back (point it at the old address again) is just as fast. The way back needs the OLD target written down first.
3. Do NOT switch the record to DNS-only: that would expose the old server's address and change where voters' traffic goes today.
4. So the `votebot.` step is: at the DNS step (after D5b), change ONLY its target to the production host's address (your note gives it), in the same step as the apex and `www`; the written-down old target is the rollback. There is NO TTL step for `votebot.` (the apex and `www` TTL question is separate and Ramon's).

## One more read for you and Ramon (added to the five in `6bb797e`)
6. Cloudflare's SSL/TLS encryption mode for the zone (SSL/TLS, Overview): Ramon looks and tells you the mode. For a proxied record the origin certificate (it names `votebot.`: `cf15eaa61`) is checked according to that mode: "Full" or "Full (strict)" accept it; "Flexible" would talk to the origin without encryption and may loop or fail against the production website's block. Report the mode (a word) and whether the origin answers through the proxy as expected after the target changes (the first read after the move: `/` through the public `votebot.` name answers 200 and shows the Voatz page).

## Unchanged
Checks 1 to 5 of `6bb797e` as corrected in `03dedc6`. Not authorized: unchanged.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
