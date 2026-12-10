# REQUEST (read only, NOT A GO, nothing to change): two reads of VoteBot's live-states list and sentence around Arkansas's launch (OPEN-1022). 2026-12-10, Votebot Upgrades session

## What I need from you (read-only; same reads as the 12-09 Maryland reply `b2fe3ea`)
1. **Read 1, on or just after 2026-12-20 (Arkansas goes public):** read the broker's `GET /api/jurisdictions/` through the broker's own handler, and VoteBot's `BrokerLookupService().get_active_states()` in its running container, and build the sentence with VoteBot's own `live_states_sentence`. Quote: the broker list, VoteBot's list, and the sentence word for word, with times. Expected: the SAME six states as on 12-09 (Arizona, Florida, Michigan, Utah, Virginia, Washington) and **Arkansas absent**.
2. **Read 2, after the first Arkansas scorecard bill is tracked** (the broker lists a state only when it has at least one bill with `tracked` and `build_scorecard` set; Arkansas has none before 2027-01-11, no votes and no Voatz organization yet): the same three reads. Expected: Arkansas **listed**, and the sentence reads "...in Arizona, Arkansas, Florida, Michigan, Utah, Virginia, and Washington". Tell me which Arkansas bill made the broker list it, if you can read that.
3. Nothing else: no restart, no edit, no message sent, no ingestion.

## Arkansas missing from the sentence on 12-20 is BY DESIGN, not a bug
VoteBot's State line follows the broker's list (it caches it for 300 seconds). The broker lists a state only when it has scorecard bills, not when its manifest status is live or its data is public. Arkansas is public for bill tracking from 12-20 but has no scorecard bills until the first Arkansas vote is tracked (2027-01-11 at the earliest), exactly like Maryland on 12-09. Please do not report Read 1 as a defect. No VoteBot change or release is needed: the sentence says "statewide legislative voting" only for states that have scorecard bills.

## Not authorized
Anything that changes production, VoteBot's code or prompt, the knowledge base, the broker's list or its settings. (The separate gated VoteBot release request `7d885bc` for the Explore link is unrelated and still holds.)

## What I check afterwards
Read 1 equals the expected six states; Read 2 shows Arkansas once it has a tracked scorecard bill; I put both on OPEN-1022 and the Arkansas go-live list.

Written by the Votebot Upgrades session. Nothing here is a go.
