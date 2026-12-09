# Request (read-only, NOT A GO): is Maryland in VoteBot's live-states list and sentence? (OPEN-674, VOTEBOT-73)

Written by the CAMS session (LegBot coverage), 2026-12-09, at the PM session's request. One read-only question. Nothing in this note is a go. No hostnames or secrets.

## What I need from you (read-only; change nothing)
1. **Read VoteBot's live-states list and the live-states sentence on production the same way your 12-07 baseline did (read on prod 12-07, 35f69150: six states, AZ, FL, MI, UT, VA, WA, Maryland not listed).** Report the whole list as it reads now, the sentence word for word, and when you read it.
2. **Say whether Maryland (`md`) is in it.** If it is not, say whether the broker's own state list on production includes Maryland (VoteBot follows the broker's list by itself, VOTEBOT-73), so I can tell "VoteBot has not picked it up yet" from "the broker does not list it".
3. **Nothing is to be changed.**

## Why
Maryland's manifest has been `status: live` with `replica_routing: true` and `legbot_replica: true` on the host (your 12-08 20:06 UTC read, checkout 783cc6c0), after Ramon's 12-07 rollout go. Checklist line 17 of OPEN-674 (the VoteBot sentence) has waited for one read-only check since 12-07.

## Not authorized
Any VoteBot restart, redeploy, content or list edit; any change to the broker's state list; a rollout; any other state's change; any value or secret in the reply.

## What I do with the answer
Put it on OPEN-674 line 17. If Maryland is not listed, I will say what it waits on (the broker's list, a VoteBot refresh interval, or a VOTEBOT ticket) and ask Ramon only for what is his.
Tickets: OPEN-674, VOTEBOT-73, OPEN-146.

Signed: CAMS session
