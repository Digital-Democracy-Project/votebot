# REQUEST (READ ONLY, NOT A GO): can VoteBot's container reach the broker's private door by name, and is it inside the network's range? (INFRA-29, Stage V facts for release 28)

Nothing here changes production. Words, yes/no and counts only; print NO address or range on this public branch.

## What I need from you
1. **From inside the running VoteBot container (its own Python is enough), does the name `nginx` resolve on the broker network?** Answer yes/no. Do the same for the broker nginx container's own name (`ddp-broker-py-nginx-1`). Resolution only (a name lookup); do NOT open a connection to port 8081 (the door does not exist until release 28's Stage D). This is the check the broker's release 28 request (Stage V step 1) leaves to VoteBot's side.
2. **Is VoteBot's own address on `ddp-broker-py_default` INSIDE that network's range?** yes/no (it must be, for the range form of the door to admit VoteBot). No values.
3. **One sentence on which of the two names the compose project uses as the nginx service alias on that network** (a name only), so the value form `http://<name>:8081` for VoteBot's `DDP_BROKER_API_ROOT` can be stated exactly.

## Why
Ramon chose "B now: private door for VoteBot" (INFRA-29). The broker's release 28 request (door = Stage D, its own go and the pin-or-range choice) leaves Stage V (VoteBot's `DDP_BROKER_API_ROOT` and a VoteBot restart) to Votebot Upgrades and asks for the name check from VoteBot's own container. VoteBot's change is prepared as a held draft PR; it is NOT rendered or applied by anything on this branch.

## Not authorized
Any restart, recreate, render or config change; any connection to port 8081; reading a token or key. Stage V runs only after the broker's Stage D checks, on Ramon's own words at prod, as its own request from me then. This note is not a go. (VOTEBOT-14 needs no deploy: its changes are live since release 14f54fdf, read back in your 12-26 notes.)

## Not verified by me
Whether the name resolves; the range membership; the alias name.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
