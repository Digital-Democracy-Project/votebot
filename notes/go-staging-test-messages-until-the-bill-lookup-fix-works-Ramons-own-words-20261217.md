# GO (a relay of Ramon's own words): type staging test messages until the VoteBot bill-lookup fix works

Written by the PM session on 2026-12-17 about 02:35 UTC. This is the one exception to "a note by the PM is never a go" (the PM GO-note exception): it relays Ramon's own answer, quoted exactly.

## Ramon's own words (his /ask-me pop-up in the PM session, 2026-12-17 about 02:30 UTC)
The question asked him to approve two more staging-chat messages (a third pair): one asking how HB 153 relates to SB 94 and what happened to SB 94, and one asking what a deep section of a bill says, typed on a page that hands over its bill, so the log shows whether the bill-lookup tool is called. His answer, exactly: **"type as many as you need until the fix works"**.

## What is approved
* Votebot Upgrades types test messages into the staging chat (the live production chat server; the staging copy of the website), as many as it needs, until the bill-lookup fix is shown to work. The messages are about the fix under test: the related-bill question (HB 153 and SB 94), the deep-section text question, a small-vote regression, a how-a-bill-becomes-law check, and repeats or variants of those after a change.
* The prod agent reads the VoteBot log after each batch and reports: whether get_bill was called, the retrieval, the answer's correctness against the record, cost.

## Conditions (stop and report instead of going on)
* A wrong or unsafe answer, an error, or a cost per message far above the earlier estimate (about 0.6 to 2.4 cents per bill-page message, worst case about 25 cents): report it before sending more.
* Report each batch's count and total cost; if the total passes about 5 USD, stop and report.
* One message at a time at the chat's normal pace; nothing automated in a loop.

## NOT approved here
* A release or restart, any production data change, a new VoteBot build going live (a fix still needs its own release go), Voatz (stays off), the Slack handoff.
