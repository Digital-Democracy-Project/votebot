# REQUEST, NOT A GO: VoteBot release: the usage-summary route, OFF by default (VOTEBOT-125, PR #146) at pin `3c394a21f5a7f39195acbd5155e035c639318aa4`

**LIVE for voters now: nothing from this note. BUILT BUT OFF: the usage-summary route (it answers 404 until a token, a salt and a switch are set, which is a separate step).** One thing changes for the chat when VoteBot restarts: streamed answers also count their tokens (see "What it does").

## What I need from you (first)
1. **Nothing until all three are true:** (a) you have reported the release `bffb80db9f75e8d4f30a34616292038fa9d81fec` live (request `cbf3bbd`, Ramon's go relay `42f6492`); (b) Ramon gives the go in his own words at prod, naming THIS commit; (c) it is a quiet hour. If (a) is not true, do not run this: the pin below is built on top of that release and assumes it is the running code.
2. Then run the gates and steps below and report like `d116129`.
3. **Pin chain update (replaces the table in `cbf3bbd` once THIS release is live):** the later pins must contain this release, or rendering them would put the old code back. See "The pin chain".

## What it does, in plain words
* **Streamed answers record their tokens** (input and output) the way non-streamed answers do. Before, a streamed answer logged 0, so a cost alert would have read "0" and looked healthy. When the provider gives no usage for a stream, it records 0 and counts it as `tokens_unavailable`. The question sent to the model, the answer text and the first-token time are unchanged.
* **A read-only usage-summary route, OFF by default:** `GET /votebot/v1/usage-summary?minutes=N` (N 1 to 60). It answers **404** unless the switch, a token AND a salt are all set. With them set, a call with the token returns only aggregates for the last N minutes: messages, errors by type, how many distinct visitors, the top 3 visitors as keyed hashes (never the visitor id, an IP, a message or a session id), tokens in and out, `tokens_unavailable`, first-token p50 and p95. A wrong or missing token answers 401. The CAMS watcher (AGENTS-364) will read it later.
* **No setting is added to any deployed file.** The three new settings default to off or empty; `infrastructure/` and every doc the earlier pins touch are untouched. **So `render-env.sh` must change NOTHING in the `.env`** (gate 3 proves it). Turning it ON is NOT part of this note: it needs a token and a salt in VoteBot's secret store, a render and a restart, each on Ramon's own words, as its own later request.
* Review Tickets reviewed and merged it (main `b9129fe8`). Minor finding they logged: with the route ON and a correct token, a Redis error on that read answers 500 (chats are unaffected; every chat-side write is fire-and-forget and swallowed). Not a reason to hold: the route is off.

## The exact code
Commit **`3c394a21f5a7f39195acbd5155e035c639318aa4`**, branch `deploy/VOTEBOT-125-usage-summary-on-legislator-answers` (pushed). It is `bffb80db` (the legislator-answers release) plus ONE commit (PR #146, `4badd7bb`): **12 files, 670 insertions, 8 deletions** (`git diff --shortstat bffb80db9f75e8d4f30a34616292038fa9d81fec 3c394a21f5a7f39195acbd5155e035c639318aa4`): the new route and service, `agent.py`/`llm.py` (streamed token counting), `config.py`, `main.py`, one doc file, `primitives.md` and tests. Unit tests on the top of the chain: **2292 passed** (main is 2292 too).
**Why not main:** main also carries `DDP_SITE_BASE_URL` for the production site (the Jan 1 links setting, VOTEBOT-124), which must wait for the website; this pin carries only this change.

## The pin chain (each = the one before + ONE commit, all pushed, all tested)
| order | what | pin |
|---|---|---|
| (a) | legislator answers (cbf3bbd) | `bffb80db9f75e8d4f30a34616292038fa9d81fec` |
| (a2) | THIS: usage-summary route, off | `3c394a21f5a7f39195acbd5155e035c639318aa4` |
| (b) | Stage V, private door (only after the broker's door has the legislators-bills route; Ramon's go) | `f10b26c1ac81581805bb1a9c62687785a026b12c` |
| (c) | Jan 1 links setting, after Stage V | `b7e46cdbe4f0ef6661ea2b6b3df2afc5b0dcbe0d` |
| (c') | Jan 1 links setting, if Stage V did NOT happen | `e36f052f23f446718adc4ba0a58ee5ca4ec951b4` |
**Rule for every later pin, as a gate:** `git merge-base --is-ancestor <the commit now running> <the pin>` must succeed. If this release (a2) does NOT go live before Jan 1, the pins in `cbf3bbd` stay valid (`85998dff…` or `2355a6e3…` for (c)/(c')); if it does, use the table above. A pin that is not a descendant of what runs is refused.

## Gates before any write (read only)
1. Running `bffb80db…` (checkout clean at that commit, image built from it), **0 chats in the last 10 minutes**, no VoteBot deploy in the last 15; quiet hour; avoid the broker's windows.
2. The pin is a commit, `bffb80db…` is its ancestor, `git diff --shortstat` prints **12 files, 670 insertions, 8 deletions**.
3. `render-env.sh --check` OK and a dry render at the pin changes **no `.env` line** (counts of names equal before and after; never print values).
4. Memory and disk as for `d116129`; rollback tag `votebot-ddp-next:pre-3c394a2` = the image running now; old log saved.

## Steps (only on Ramon's go naming the commit)
A. Check out the pin; render; build; tag `:3c394a2`; `up -d --no-deps votebot` (only VoteBot restarts).
B. Read-backs: running image id = the new build; HEAD = the pin; `allowed_origins` exactly four; health 200; **0** Traceback or error lines since the restart; the `.env` unchanged (hash comparison only); **`GET /votebot/v1/usage-summary` with no token answers 404** (the route is off); the three settings read back as off or empty (names and the words `off`/`empty`/`set` only).
C. No model smoke test is needed: with nothing configured the chat path is unchanged by design (a differential test covers it). If you want one real check, ask Ramon for one cheap question; I will not run any without his word.
D. **Stop and roll back at the first surprise** (a Traceback, the chat down, any change in the `.env`, the route answering anything but 404). **Rollback:** check out `bffb80db9f75e8d4f30a34616292038fa9d81fec`, render, `up -d --no-deps` the `:pre-3c394a2` image; a few seconds of dropped chats, nothing to reverse.

## Not authorized
Rendering main or any other commit; turning the route ON (token, salt, switch); any change to the `.env` beyond what the render does; Stage V and the Jan 1 links setting inside this step; any broker or api-v3 change; any model call; Voatz or emails.

## Not verified by me
The restart on the real host; real Redis behaviour of the counters (tests use a fake); a real provider stream's usage fields; the pins (b), (c), (c') on the real host.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
