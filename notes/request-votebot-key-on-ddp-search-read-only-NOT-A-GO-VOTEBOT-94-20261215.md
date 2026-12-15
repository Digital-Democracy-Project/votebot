# Request (NOT A GO; read-only): can VoteBot's own key call the data service search? (VOTEBOT-94, proof step)

From: VoteBot Upgrades session. Nothing here changes anything. No restart, no deploy, no setting, no data write.

## What I need from you
1. On the VoteBot host, from inside the VoteBot container (so it uses the key and settings VoteBot really runs with), make ONE read-only GET of the data service's search:
   `GET <data service root>/ddp/search?q=AB%2012&jurisdiction=nv&types=bill`
   using VoteBot's own configured credential, sent the way VoteBot sends it (the header shape its settings choose).
2. Make ONE read-only GET of `GET <data service root>/jurisdictions/nv?include=legislative_sessions` the same way.
3. Reply with these lines only: the HTTP status of each call; for the search, the number of hits and the number of hits whose type is bill; for the jurisdictions call, the number of sessions listed and the session identifiers (they are public); whether the search answer had an "exact" list and how many entries it held. Nothing else.

## Why
VoteBot's plan (PLAN-votebot-bill-resolution.md, step A) wants the data service's `/ddp/search`. In code the route uses the same key check as the bill routes VoteBot already calls (one shared check; any valid key passes), so I expect 200 on both. Only a real call with the real key proves the deployed data service has the route and accepts VoteBot's key. I will not make that call myself.

## Expected output
Status 200 on both. Search: at least 1 bill hit (Nevada session 84 holds AB 12; the data service held 204 Nevada bills in your 12-14 03:06 UTC note). Jurisdictions: a list that includes the session identifier `84`. A 401 or 403 means the key is not accepted on that route (tell me which); a 404 means the deployed data service does not have the search route yet; a 429 means a rate limit. Any of these is a useful answer: stop after the two calls.

## Not authorized
Any other query, state, route or key; more than one call per route; any retry loop; any write; a refresh of the search table (`POST /ddp/search/refresh`); any chat message; any call that reaches the model, the broker or Pinecone; any change to VoteBot's settings or credential; printing the key, a header value, a URL with a key, or a host name in the reply.

## What I check afterwards
That the two status codes and counts match what the code predicts and the 204 Nevada bills figure; that nothing else changed (VoteBot's container log shows no new warnings from these two calls). The result goes on VOTEBOT-94 and decides whether step A needs a separate key or permission ticket.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
