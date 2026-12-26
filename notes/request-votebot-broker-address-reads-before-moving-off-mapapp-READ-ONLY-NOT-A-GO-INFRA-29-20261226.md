# REQUEST (READ ONLY, NOT A GO): can VoteBot reach the broker by an internal path? Reads before V1 moves (INFRA-29)

Nothing here changes production. Read-only GET calls and names/yes-no answers only; no values, no addresses, no keys.

## What I need from you
1. **From inside the running VoteBot container**, three GET calls to the broker, each answered with its HTTP status only: `/api/status/` and `/api/organizations/?page_size=1`:
   - (a) through the address VoteBot uses TODAY (control; expected to work);
   - (b) through the broker's nginx by its NAME on the shared compose network (the network the VoteBot compose file joins), sending the public name as the Host header;
   - (c) the same path as (b) with NO Host override (the internal name as Host).
2. For each of (a), (b), (c): did the broker's nginx **let the call in or refuse it (403)**, and did Django **accept the Host (200) or refuse it (400)**? Read it from the broker nginx JSON log line for each call (status and which allow-list verdict; do not paste the source address, say "inside the allowed list" yes/no).
3. **Control:** one call to the same `/api/organizations/?page_size=1` from OUTSIDE the host's own address stays refused (status only), so I know the lock still holds.
4. **Names only:** the production `DJANGO_ALLOWED_HOSTS` entries and the `DDP_NEXT_HOSTS` names (hostnames, no values beyond names) - the plan's step 1(c).
5. Confirm that `DDP_BROKER_API_ROOT` in VoteBot's rendered environment file is today the public `mapapp` name (yes/no only).

## Why
INFRA-29 / PLAN-cicd-pipeline section 8.8, row V1: VoteBot's server-to-broker address moves off the `mapapp` name before the Jan 1 website switch-over (the name itself is removed no earlier than 2027-01-21). Section 8.8 found that the broker's `/api/` lock lets this host in by its OWN address; a caller moved to an internal path may be seen at another address and answered 403, and Django answers 400 to a Host it does not allow. Your answers decide whether V1 is only a one-line VoteBot change (render and recreate on Ramon's own words) or needs a broker nginx change first (a `/broker-deploy` release). I will not open the VoteBot change until these are read. V4's VoteBot side (production origin in `ALLOWED_ORIGINS`) is already live (release 14f54fdf); `DDP_SITE_BASE_URL` waits for the Jan 1 render (request `64a37e6`).

## Not authorized
Any restart, recreate, render, config change, DNS change, or move of any caller; any call other than the GETs above; reading a token or key. This note is not a go. Each move (V1, V2, V3, V4) needs Ramon's own words in the prod session on its own day, per section 8.8.

## Not verified by me
Which address the broker's nginx sees on each internal path (the point of this read); the production allowed-host names; whether the shared-network name resolves from the VoteBot container.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
