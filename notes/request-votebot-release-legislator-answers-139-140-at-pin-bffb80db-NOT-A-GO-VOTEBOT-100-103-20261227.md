# REQUEST, NOT A GO: VoteBot release: legislator answers (VOTEBOT-100, VOTEBOT-103; PRs #139 and #140) at pin `bffb80db9f75e8d4f30a34616292038fa9d81fec`

**LIVE for voters now: nothing from this note. BUILT BUT OFF: nothing; this release turns two answers ON the moment VoteBot restarts (there is no switch).**

## What I need from you (first)
1. **Nothing to do until Ramon gives the go in his own words at prod, naming this commit.** Ramon said (relayed by the PM, 12-26 about 23:30 UTC): "unless we have some super compelling reason not to release these, i say we deploy them now". This note says plainly what I found; the go is his.
2. When he does: run the gates and steps below, report like `d116129`.
3. **Treat two earlier notes as superseded the moment this release is live:** `64a37e6` (the Jan 1 links setting, pin `30738b8b`) and `e14e36a` (Stage V, pin `31d08836`). If either were rendered after this release it would put the OLD code back (they do not contain this release). Their replacements are in "The pin chain" below.

## What it does (plain words)
* **Legislator page:** asked "what did this legislator sponsor?", VoteBot now reads the legislator's sponsored bills (both roles, with counts, first page of 20, in the broker's order) from the broker by the legislator's id and says so; a "none found" answer says "in our records, maybe a data gap", never that the legislator sponsored nothing. (VOTEBOT-103, #140.)
* **Typed name with a state:** a typed legislator name uses the state the voter named only to narrow a list, and the model is shown every candidate with its state and whether the person is current. (VOTEBOT-100, reworked after Ramon's "a filter in front of the model is a red flag", #139.)
* **No other change.** No setting, no new dependency, no migration. Review Tickets reviewed both (code good; mutants failed as they should); both are merged to main (`4e703df`).

## The exact code
Commit **`bffb80db9f75e8d4f30a34616292038fa9d81fec`**, branch `deploy/VOTEBOT-100-103-legislator-answers-pin` (pushed). It is the LIVE commit `14f54fdf8c5eb1ca934ff398bb9075757bd2a578` plus ONE commit: 8 files, **722 insertions, 19 deletions** (`git diff --shortstat 14f54fdf8c5eb1ca934ff398bb9075757bd2a578 bffb80db9f75e8d4f30a34616292038fa9d81fec`). The source files (`src/`) are byte-identical to main's. `infrastructure/` and all docs are untouched, so **`render-env.sh` must change NOTHING in the `.env`** (gate 3 proves it). **Why not main:** main also carries `DDP_SITE_BASE_URL` for the production site (the Jan 1 links setting, which must wait for the website to be live) and docs.
Unit tests on this pin: **2271 passed**, 0 failed (main: 2274; the 3 extra are the Jan 1 links test I left out on purpose).

## Reasons NOT to release: I looked, honestly
* **None that stops it.** Both answers fail soft: if the broker cannot answer, VoteBot answers as before, without the sponsored list; no error to the voter.
* **The broker route is in the live broker's code:** `GET /api/legislators/{id}/bills/` (BROKER-348, merged 10-29) is an ancestor of the live broker pin `b3158fc5`. **I have not read a production note showing a live call to it: please read it** (gate 5).
* **api-v3:** #139 changes the parameters of VoteBot's existing api-v3 people lookup (no new field is read). **Not verified** against the api-v3 version live now (core `6a5e471e`); the smoke test (question 2) is the proof.
* **One real conflict with Stage V (the private door), for Ramon and Broker Upgrades:** the door's list holds nine paths and **`/api/legislators/{id}/bills/` is NOT one of them**. After Stage V this release's sponsored-bills answer would silently stop (it fails soft to "no list"). So either Broker Upgrades adds that tenth path to the door before Stage V, or Stage V waits until after Jan 1. I will not post Stage V's go-ahead until one of those is true.

## The pin chain (one change at a time)
| step | when | what | pin (all on the chain, each = the one above + ONE commit, pushed) |
|---|---|---|---|
| (a) | now, a quiet hour, Ramon's go | THIS release | `bffb80db9f75e8d4f30a34616292038fa9d81fec` |
| (b) | after the broker's release 36 Stage D2 AND the door has the tenth path; Ramon's go | Stage V: `DDP_BROKER_API_ROOT` to the door | `e8f546c006b08536e248dc722789f0ce43bc3c56` (branch `deploy/INFRA-29-stage-v-door-pin-on-legislator-answers`) |
| (c) | Jan 1, after the website is live; Ramon's go | VOTEBOT-124 links setting | `85998dff015f6f480d1d37d0a2493d43ce7cbe84` (on top of (b)); **if Stage V did not happen**, use `2355a6e38664d17b9492eda70817914f27b6f3d4` (this release + the links setting only) |
Each later pin contains this release, so rendering it never removes it. Each is exactly one commit on its parent (`git diff --stat <parent> <pin>` shows only the files named in its own note). Unit tests on (c): 2274 passed.

## Gates before any write (read only)
1. Checkout clean and at `14f54fdf8c5eb1ca934ff398bb9075757bd2a578`; the running image is the one built from it; **0 chats in the last 10 minutes** (`answer_usage` lines); no VoteBot deploy in the last 15 minutes. Quiet hour; avoid the broker's windows (release 35/36 stages, the nightly chain, the 09:29 UTC certificate renewal line).
2. The pin is a commit; `14f54fdf` is its ancestor; `git diff --shortstat` prints **8 files, 722 insertions, 19 deletions**.
3. `render-env.sh --check` OK, and a dry render at the pin changes **no line** of the `.env` (the names counts equal before and after).
4. Memory and disk as for `d116129`. Rollback tag set: `votebot-ddp-next:pre-bffb80d` = the image running now; the old log saved.
5. **Read-only broker check (the route this release uses):** in the broker's proxy log of the last 30 days, the count of `GET /api/legislators/*/bills/` requests and their statuses (names and counts only). If the route has answered 200 for the website's calls, say so; if 0 calls ever, say so: that does not stop the release (fails soft) but changes how to read the smoke test.

## Steps (only on Ramon's go naming the commit)
A. Check out the pin; `render-env.sh`; `build`; tag `:bffb80d`; `up -d --no-deps votebot` (only the VoteBot container restarts; healthy in about 33 s last time).
B. Read-backs, like `d116129`: running image id = the new build; HEAD = the pin; `allowed_origins` still exactly four; the health route 200; **0** `Traceback`/error lines since the restart; the `.env` unchanged (hash-inequality check only; never print it).
C. **Smoke test (Ramon's word is needed: real model calls, about 0.03 USD each; two questions).** The Mac session sends them over the chat's own websocket against the production VoteBot server, as the four stage questions in `82dd6ee`..`495fd59` were run, and posts the answers on this branch:
   1. A legislator page: "What bills has this legislator sponsored?" (a legislator with sponsored bills in the broker). **Pass:** a list with counts and the "broker's order" wording, no bill that is not in the broker's list, no claim of "newest first"; and in the broker's proxy log the matching `/api/legislators/<id>/bills/` call with status 200.
   2. A typed name with a state named in the question, where two states have a person of that name. **Pass:** the candidates are narrowed by the stated state, the answer names the right one, and VoteBot does not drop a valid candidate.
   You then read: VoteBot's log for these two chats (`answer_usage`, 0 errors, no `Broker lookup failed`), and the broker log count from gate 5 went up by the expected calls.
D. **Stop and roll back at the first surprise** (any Traceback, the chat down, a wrong or invented bill in question 1, a refused state in question 2). **Rollback:** check out `14f54fdf8c5eb1ca934ff398bb9075757bd2a578`, render, `up -d --no-deps` the `:pre-bffb80d` image (the previous build) and read back `allowed_origins`; a few seconds of dropped chats, nothing to reverse.

## Not authorized
Rendering main or any commit other than the pin named in Ramon's go; any broker or api-v3 change; the Jan 1 links setting (VOTEBOT-124) or Stage V (INFRA-29) inside this step; any model call beyond the two smoke questions Ramon approves; Voatz or emails.

## Not verified by me
The restart on the real host; the live api-v3 behaviour for the narrowed people lookup; whether the broker has ever answered the sponsored-bills route in production; the three later pins on the real host.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
