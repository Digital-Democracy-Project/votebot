# REQUEST, NOT A GO: Stage V (INFRA-29): VoteBot's broker address moves to the private door, at pin `f10b26c1ac81581805bb1a9c62687785a026b12c`

**Supersedes my earlier Stage V request `e14e36a` (pin `31d08836`)**: that pin is built on the OLD live commit and would remove the legislator answers and the usage route if rendered after those releases. Do not use it.
**LIVE for voters now: nothing from this note. BUILT BUT OFF: nothing.** When it runs, VoteBot's reads of the broker go through an internal door instead of the public name; nothing else changes.

## What I need from you (first)
1. **Nothing until ALL of these are true, in this order, each read by you (not by me):** (a) VoteBot `bffb80db9f75e8d4f30a34616292038fa9d81fec` is live (request `cbf3bbd`); (b) VoteBot `3c394a21f5a7f39195acbd5155e035c639318aa4` is live (request `b9a6d9d`), so that `3c394a21` is the commit RUNNING; (c) the broker's release 36 (door value, Stage D2, form B: the network range) is live AND its door checks are clean; (d) **the live door has the tenth read** (BROKER-988, `/api/legislators/<uuid>/bills/`), which VoteBot's legislator-page answer needs: `dc exec -T nginx nginx -T | grep -c 'legislators.*/bills/'` prints at least 1 (the door's earlier list had nine reads and not this one; it is in release 36's bundle). (e) Ramon's own words at prod naming THIS commit. (f) a quiet hour.
2. Then run the gates and steps below and report like `d116129`.
If any of (a) to (d) is false, do not run it; post what is missing and wait.

## What it does, in plain words
VoteBot reads the broker's data (scorecards, positions, organizations, bill analysis, concept poll, the live-states list, bill resolve, a legislator's sponsored bills) through the public name today. After release 36 the broker has an internal-only door (port 8081 inside its nginx container, never published) that answers exactly VoteBot's ten GET reads, to the broker network's range (Ramon chose the range form, 12-26), and sends the public name as Host so Django is unchanged. Stage V changes ONE VoteBot setting, `DDP_BROKER_API_ROOT`, from the public name to `http://nginx:8081`, then VoteBot restarts. You already read (`528cf2e`): the name `nginx` resolves from VoteBot's container, its address is inside the range, the alias is `nginx`. **Not on the Jan 1 critical path: VoteBot works today on the public name; this only closes one more use of that name.**

## The exact code
Commit **`f10b26c1ac81581805bb1a9c62687785a026b12c`**, branch `deploy/INFRA-29-stage-v-door-on-usage-summary` (pushed). It is `3c394a21f5a7f39195acbd5155e035c639318aa4` plus ONE commit (votebot PR #144, `7ae60cc8`): **3 files, 12 insertions, 2 deletions** (`infrastructure/docker/prod.env.defaults`, `README.md`, `docs/RUNBOOK-civic-host-ddp-next.md`), **no source code change**. Prove it: `git diff --shortstat 3c394a21f5a7f39195acbd5155e035c639318aa4 f10b26c1ac81581805bb1a9c62687785a026b12c` prints `3 files changed, 12 insertions(+), 2 deletions(-)`. **Ancestor gate:** `git merge-base --is-ancestor <the commit now running> f10b26c1ac81581805bb1a9c62687785a026b12c` must succeed (the running commit must be `3c394a21…`). Unit tests at the top of this chain: 2292 passed.

## Gates before any write (read only)
1. Gates (a) to (d) above, each read and written down. VoteBot's checkout clean at `3c394a21…`, the running image built from it; **0 chats in the last 10 minutes**; no VoteBot deploy in the last 15; quiet hour; not inside the broker's windows (its release stages, the nightly chain, the 09:29 UTC certificate line).
2. The pin is a commit; the ancestor gate passes; the shortstat prints exactly the three files above.
3. `render-env.sh --check` OK, and a dry render at the pin changes **exactly ONE line** of the `.env`: `DDP_BROKER_API_ROOT` (say "1 name changed: DDP_BROKER_API_ROOT"; never print values).
4. From VoteBot's own container (its own Python): a GET of `http://nginx:8081/api/jurisdictions/` prints status **200**, and a GET of `http://nginx:8081/api/bills/` prints **404** (a path that is not on the door); print status words only, never a body. (This is read-only and goes to the door, which exists after release 36.) If the first is not 200: STOP, do not render.
5. Memory and disk as for `d116129`; rollback tag `votebot-ddp-next:pre-f10b26c` = the image running now; old log saved.

## Steps (only on Ramon's go naming the commit)
A. Check out the pin; render; build; tag `:f10b26c`; `up -d --no-deps votebot` (only VoteBot restarts; about 33 s last time).
B. Read-backs: running image id = the new build; HEAD = the pin; `allowed_origins` exactly four; health 200; **0** Traceback/error lines since the restart; the VoteBot log has **no `Broker lookup failed`** for 10 minutes; in the broker's nginx log, `"server_port":8081` lines from VoteBot's address with status 200 on the reads and **no 403** (a 403 means the door's allowed range does not contain VoteBot: STOP and roll back; the door fails closed, never open); the public-name lines from VoteBot stop appearing.
C. **Optional, needs Ramon's word (a paid model call, about 0.03 USD):** one chat question on a legislator page ("what bills has this legislator sponsored?"), which exercises the tenth read through the door end to end. Pass: the answer lists the bills with counts and the broker log shows `/api/legislators/<id>/bills/` 200 on port 8081. The Mac session sends it; I will not without his word.
D. **Stop and roll back at the first surprise** (any 403 or 5xx on the door, any `Broker lookup failed`, the chat down, a Traceback). **Rollback (instant, no broker restart):** check out `3c394a21f5a7f39195acbd5155e035c639318aa4`, render (the public name is back), recreate VoteBot from the `:pre-f10b26c` image; a few seconds of dropped chats, nothing to reverse. To close the door itself: unset `VOTEBOT_DOOR_SOURCE_CIDR` and recreate the broker's nginx (the broker's own steps).

## The pin chain after this one
Jan 1 links setting (VOTEBOT-124), after Stage V: **`b7e46cdbe4f0ef6661ea2b6b3df2afc5b0dcbe0d`** (= this pin + that one commit). If Stage V does NOT happen: `e36f052f23f446718adc4ba0a58ee5ca4ec951b4` (on `3c394a21`). Same ancestor gate for each.

## Not authorized
Rendering main or any other commit; Stage V before (a) to (d) are true and read; the Jan 1 links setting inside this step; turning the usage route on; any broker change; any model call except the optional question in C on Ramon's word; Voatz polls or emails (unchanged).

## Not verified by me
The door on the real network (release 36 first); the live door's tenth read; the restart time (an estimate); that the dry render changes exactly one line (gate 3 proves it).
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
