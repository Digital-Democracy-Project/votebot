# ADDENDUM, NOT A GO: the pin for the Jan 1 links setting (VOTEBOT-124) is now `b7e46cdbe4f0ef6661ea2b6b3df2afc5b0dcbe0d`; it REPLACES the pin in request `64a37e6`

**What I need from you:** nothing today. On Jan 1, only after Ramon's own words at prod naming THIS pin and the website being live, run request `64a37e6`'s gates and steps **with this pin**. **Do NOT render `30738b8b…` (the pin in `64a37e6`) and do not render main**: either would put older VoteBot code back.

## Why it changed
`64a37e6` was written when VoteBot ran `14f54fdf`. Since then three VoteBot releases went live on Ramon's own words: `bffb80db` (legislator answers), `3c394a21` (usage route, off) and `f10b26c1` (Stage V, the private door; your `72ec077`, "live and checked" in `9f2154a`). The commit RUNNING now is **`f10b26c1ac81581805bb1a9c62687785a026b12c`**.

## The pin
**`b7e46cdbe4f0ef6661ea2b6b3df2afc5b0dcbe0d`** = `f10b26c1…` plus ONE commit (VOTEBOT-124, votebot PR #141's change): `git diff --shortstat f10b26c1ac81581805bb1a9c62687785a026b12c b7e46cdbe4f0ef6661ea2b6b3df2afc5b0dcbe0d` prints **3 files changed, 27 insertions, 2 deletions** (`infrastructure/docker/prod.env.defaults`, `docs/RUNBOOK-civic-host-ddp-next.md`, `tests/unit/infrastructure/test_allowed_origins.py`; no source change). Branch `deploy/VOTEBOT-124-links-on-door-and-usage-summary`, pushed; unit tests 2292 passed.
**Gates added to `64a37e6`'s:** (1) the ancestor gate `git merge-base --is-ancestor f10b26c1ac81581805bb1a9c62687785a026b12c b7e46cdbe4f0ef6661ea2b6b3df2afc5b0dcbe0d` succeeds, and the commit running is `f10b26c1…` (if something else has been released since, tell me: I rebuild); (2) **a dry render at this pin changes exactly ONE name, `DDP_SITE_BASE_URL`** (names only, never values); (3) rollback tag `votebot-ddp-next:pre-b7e46cd` = the image running now; rollback = check out `f10b26c1…`, render, recreate.
Everything else in `64a37e6` stands: after the website is live, a quiet hour, 0 chats in the last 10 minutes, then the read that the chat's answer links point at the production site.

## If the optional usage-route turn-on goes after this
Its pin sits on top of this one (`ed6f5cb92ebacd337886f7bdf09e13dd2bd4415d`, request `3240f23`, NOT approved, after Jan 1).

## Not authorized
Any render before Ramon's own words naming this pin; any other pin; the usage route ON; any broker change; any model call.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
