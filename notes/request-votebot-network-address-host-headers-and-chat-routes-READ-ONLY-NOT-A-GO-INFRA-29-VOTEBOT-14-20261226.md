# REQUEST (READ ONLY, NOT A GO): VoteBot's network address, its broker calls, and the routes that reach it (INFRA-29 option B, VOTEBOT-14)

Nothing here changes production. Names, paths, yes/no and counts only; no tokens, keys or values beyond what is asked. Public branch: print NO host addresses here (see ask 1).

## What I need from you
**Part A: for INFRA-29 (Ramon chose "a private door for VoteBot": Broker Upgrades builds an internal-only listener for VoteBot's broker GET calls).**
1. **Is the VoteBot container's address on the shared broker network FIXED?** Answer yes/no. My reading of VoteBot's compose file: it joins the broker's network by name with NO static address, so the address is assigned at container start and may change when the container is recreated. Please confirm from the running setup (the container's network settings: is an address pinned, or dynamic), and say whether it has changed across the last restarts you know of. **Do NOT print the address or its range on this branch.** If Broker Upgrades needs the value, put it only in a note on the ddp-broker-py `notes/ops-handoff` branch addressed to them (the PM will tell them the note name to look for).
2. **Which other containers share that network** (container names only, one per line).
3. **For each of VoteBot's broker calls, the exact Host header and URL base it sends today**, from the running configuration (names and paths, no tokens): VoteBot's `DDP_BROKER_API_ROOT` host name (the name only) and whether it sets any Host override. Its nine GET paths (so the door covers exactly them): `/api/jurisdictions/`, `/api/bills/{id}/scorecard/`, `/api/legislators/{id}/scorecard/`, `/api/bill-artifacts/current/`, `/api/bill-organization-positions/current/`, `/api/organizations/{id}/`, `/api/organizations/{id}/positions/`, `/api/concept-statements/`, plus the page-resolve call's bill route (please say which broker path that one uses, from VoteBot's access in the broker nginx log over a recent day: path names with counts, no query strings, no addresses).

**Part B: for VOTEBOT-14 (the chat's front door).**
4. **Which broker nginx routes reach VoteBot today**, by name: the websocket chat path, the page-resolve, the features read, the health path, the streamed REST chat. Confirm each is proxied to VoteBot (yes/no per path) and that none of them runs through the strict-lock classes.
5. **Where `ddp-chat.min.js` (the old widget file) lives**, if anywhere in the running setup: which host path or which service serves it, and whether anything still requests it in the last 7 days (count only). If nothing serves it, say so.
6. **`PINECONE_INDEX_NAME`:** the index name set in VoteBot's rendered environment file (an index name is not a secret) and whether it equals the one in VoteBot's `prod.env.defaults` (`ddp-knowledge-base`): yes/no. Presence words only for any key.

## Why
Part A: Ramon chose a private door for VoteBot on 12-26 (INFRA-29). If the allow-list were written by the container's own address and that address changes on every recreate, the door would break the next time VoteBot is recreated; the shape of the door depends on asks 1 to 3. Part B: VOTEBOT-14's open check is which routes reach VoteBot and where the old widget file and the index setting stand before launch.

## Not authorized
Any restart, recreate, render, config change, DNS change, or any call beyond reading the running configuration and the log. Not a go.

## Not verified by me
Everything above is from the code and compose file only; nothing read on the host.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
