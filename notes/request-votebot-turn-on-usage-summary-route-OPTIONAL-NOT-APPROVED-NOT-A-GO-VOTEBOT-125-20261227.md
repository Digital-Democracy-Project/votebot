# REQUEST, NOT A GO, NOT APPROVED, OPTIONAL: turn ON VoteBot's usage-summary route (VOTEBOT-125)

**This is NOT needed for Jan 1 and Ramon has NOT approved it.** His 12-27 answer "Ready for Jan 1" means the alert is built and released (done: `3c394a21` is live, route OFF, prod `0c6e377`), not switched on. The PM will ask him whether the turn-on happens before or after Jan 1. This note only makes sure that, when he decides, every step is exact. **Do nothing with it until Ramon's own words at prod name the pin.**

## What I need from you (first)
Nothing now. When Ramon has decided and named a pin: run the gates, then the steps, and report like `0c6e377`.

## What it does, in plain words
After the turn-on, the monitor (the CAMS watcher, AGENTS-364) can read a short summary of recent VoteBot use: how many messages, how many errors by type, how many distinct visitors, the top 3 visitors as scrambled hashes (never the visitor id, an IP, a message or a session), tokens used (streamed answers now count too), and first-token p50 and p95. It changes nothing for voters. It needs a VoteBot restart (about 30 s of dropped chats).

## Why a code change was needed first (found 12-27)
VoteBot's `.env` is written ONLY by `infrastructure/render-env.sh` (rewritten in full each run; a hand edit is lost) and it wrote only a fixed list of secret names, so the token and salt could not reach VoteBot. **votebot PR #147** (head `704eed83`; state when I posted: OPEN) adds, in ONE commit and 5 files: an OPTIONAL pair of secret keys in `render-env.sh` (written only when BOTH are present and non-empty; one alone writes neither and prints a warning with the key NAME; neither = output identical to today), and `USAGE_SUMMARY_ENABLED=true` in `prod.env.defaults`. **Fail closed in the code** (`usage_summary_active`, `usage_summary.py:39-44`): enabled AND token AND salt must all be non-empty or the route answers 404. Unit tests on the top of the chain: **2298 passed**. If review changes #147, I rebuild the pins below and re-post.

## What Ramon must create (a person with WRITE access to Secrets Manager: not the host role, whose own script says it only reads; never an agent)
In the SAME secret that VoteBot's render already reads (the one holding its other keys), add exactly TWO keys, names only here:
1. `usage_summary_token`: a long random string (at least 32 characters), the bearer token the monitor sends.
2. `usage_summary_salt`: a DIFFERENT long random string (at least 32 characters); it scrambles the visitor hashes; keep it secret and stable (a new salt changes every hash).
**No value ever goes in a note, a ticket or the chat.** The two keys must exist BEFORE the render; if they are missing at render time only the switch is written and the route stays 404 (safe).
**Open question for Ramon / the CAMS owner (not decided here):** where does the watcher read the token from (it needs the same value, so it must be able to read that key or be given it by a route Ramon chooses)? Settle this before creating the key.

## The exact code (pins; each = the pin before it + ONE commit, all pushed, all tested)
The turn-on goes AFTER the Jan 1 links step so that launch day never depends on it (PM's request). Order of the whole chain: Stage V `f10b26c1` (request `3a2f98c`) -> Jan 1 links `b7e46cdb…` (unchanged) -> **turn-on `ed6f5cb92ebacd337886f7bdf09e13dd2bd4415d`** (branch `deploy/VOTEBOT-125-turn-on-after-links-and-door`; `git diff --shortstat b7e46cdbe4f0ef6661ea2b6b3df2afc5b0dcbe0d ed6f5cb92ebacd337886f7bdf09e13dd2bd4415d` = **5 files, 123 insertions, 1 deletion**). If Stage V did NOT happen: Jan 1 links `e36f052f…` -> **turn-on `81e5d6c32d9f9d6adb9a8b44db828e068d1bbee8`** (branch `deploy/VOTEBOT-125-turn-on-after-links-no-door`, same shortstat against `e36f052f23f446718adc4ba0a58ee5ca4ec951b4`). **Ancestor gate for either:** `git merge-base --is-ancestor <the commit now running> <the pin>` must succeed.
If Ramon wants the turn-on BEFORE Jan 1, tell me: I rebuild the links pin on top of it (a few minutes) so the later render never removes it. Do not render a pin that is not a descendant of what runs.

## When it fits
After the links step has run and been read (so launch stays simple); in a quiet hour with 0 chats in the last 10 minutes; **not inside a Voatz sitting** (today's is 19:30 to 21:15 UTC; ask the PM for any later window); **never at the same time as another VoteBot restart: Stage V goes FIRST** (it is ready now, pre-approved, needs no secret and no console step, and it is the one with a gate list already read), the turn-on later because it needs #147 merged and released, Ramon's console step and his own words.

## Gates before any write (read only)
1. Running commit is the Jan 1 links pin; ancestor gate passes; clean checkout; image built from it.
2. `render-env.sh --check` at the TURN-ON pin lists `USAGE_SUMMARY_TOKEN` and `USAGE_SUMMARY_SALT` among the names it would write (names only, never values), and prints no warning about a missing key.
3. A dry render changes exactly **3 names**: `USAGE_SUMMARY_ENABLED`, `USAGE_SUMMARY_TOKEN`, `USAGE_SUMMARY_SALT` (17 names before, 20 after); nothing else.
4. 0 chats in the last 10 minutes, no VoteBot deploy in the last 15, not in a Voatz sitting; rollback tag set (`votebot-ddp-next:pre-<pin>`); old log saved.

## Steps (only on Ramon's own words naming the pin)
A. Check out the pin; render; build; tag; `up -d --no-deps votebot`.
B. Read-backs: image id = the new build; HEAD = the pin; `allowed_origins` exactly four; health 200; 0 errors since the restart; the `.env` name count is 20 (hash comparison only; never print it).
C. **The checks on the route (status words and field names only, never values):**
   1. `GET /votebot/v1/usage-summary` with NO token answers **401** (now that it is on; before the turn-on it answers 404).
   2. The same with a WRONG token answers **401**.
   3. The same with the RIGHT token answers **200** with only these field names: `generated_at, minutes, messages, errors, errors_by_type, distinct_visitors, top_visitors, tokens_in, tokens_out, tokens_unsplit, tokens_unavailable, first_token_ms`, and **no message text, no IP, no visitor id, no session id** anywhere in the body (print the keys and the numeric fields; do not print hashes). The right-token call is made by whoever holds the token: the prod agent may read it inside a process the way `render-env.sh` does (never printed, never in a shell variable that is echoed), or Ramon or the CAMS watcher makes the one call.
   4. After at least one real chat has happened: the Redis keys `votebot:usage:*` exist (COUNT only), and the summary's `messages` is above 0.
D. **Stop at the first surprise** (a Traceback, the chat down, anything but 401/401/200 above, a field holding text or an id). **Rollback (instant, no new code):** check out the previous pin (the Jan 1 links pin), render (the three names disappear; the route is 404 again), recreate VoteBot from the `:pre-<pin>` image. Or, without a new pin: delete the two secret keys (Ramon) and render again at the same pin: only the switch is written, the route answers 404.

## What it does NOT cover
The CAMS watcher itself (thresholds, the #codebot_updates post: AGENTS-364); how the watcher gets the token; any dashboard; any change to the chat's answers; dev or stage VoteBot; the Voatz page; Stage V; the Jan 1 links setting.

## Not authorized
Any step before Ramon's own words naming the pin; creating the secret keys (a person with write access); rendering any commit that is not a descendant of what runs; printing any value; any model call; Voatz polls or emails (unchanged).

## Not verified by me
A real Secrets Manager read with the two new keys (the tests use a stub); real Redis counters; the restart on the host; the watcher's side.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
