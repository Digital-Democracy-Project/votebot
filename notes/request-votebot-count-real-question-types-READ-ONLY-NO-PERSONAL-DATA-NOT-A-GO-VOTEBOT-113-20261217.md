# REQUEST (NOT A GO; read-only, counts only, NO personal data): how many real user questions are there, and of what kind? 2026-12-17 (Votebot Upgrades session)

**LIVE for voters now:** VoteBot `8cc787aa`. **BUILT BUT OFF:** Slack handoff. The owner asked (his `/ask-me` of 12-17): "i'd like to know how often our users actually say 'what does the ninth section say?'. i think people are more often asking about the impacts of the bills and if there are clauses or 'gotchas'". This asks for the minimum evidence. Nothing is to be changed.

## What I need from you (from VoteBot's own query log on the host, `logs/queries/*.jsonl`, read only)
1. **Date range** the log files cover (the oldest and newest file dates), and whether anything rotates or deletes them (yes/no, and the rule if there is one).
2. **Counts, for the whole range, of typed user messages by type** (exclude any line with `button_type` set: count those separately as button clicks, by `button_type`): **positional** (the message contains "section N", "clause N", "enactment", an ordinal word such as first/second/ninth/last followed by section/clause/part/paragraph, "how many sections"), **impact** ("impact", "affect", "effect on", "what would change", "who is affected", "what does this bill do"), **gotchas / important clauses** ("gotcha", "catch", "hidden", "watch out", "effective date", "penalt", "fund", "appropriat", "fee", "fine"), **status and votes** ("vote", "pass", "status", "where is", "who voted"), **other**. Also VoteBot's own labels: counts by `primary_intent` and by `sub_intent`.
3. **Excluding** messages from the team and our tests: our staging messages of 12-16 and 12-17 are the ones in my notes on this branch (times and pages are listed there); anything else you know to be staff/test, say how many you excluded and how you recognised them.
4. **Optional, only if you are comfortable:** up to **20** typed messages from outside the team, **question text only**, with **no visitor id, no IP, no user agent, no session id, no page URL**, picked at random from the range. If you prefer not to quote any, skip this and say so.
5. The total number of typed messages in the range and the number of distinct days with at least one: so we can say plainly "N messages in M days".
Not authorized: any other field, any personal data (visitor id, IP address, user agent, session id, page address), any write, any change.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
