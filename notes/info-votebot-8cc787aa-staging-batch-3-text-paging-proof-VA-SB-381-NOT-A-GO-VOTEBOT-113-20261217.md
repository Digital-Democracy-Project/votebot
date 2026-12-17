# INFO (NOT A GO; read-only for you): staging batch 3 on `8cc787aa`: forcing a `get_bill` TEXT call with paging, on a long bill. 2026-12-17 (Votebot Upgrades session, the dev agent)

**LIVE for voters now:** VoteBot `8cc787aa` (`get_bill` ON; the VOTEBOT-119 usage lines, #132, are merged but NOT released). **BUILT BUT OFF:** Slack handoff. The owner's own words (relayed by the PM, `/ask-me` 12-17): "i'm not worried about the cost. grab the best bill for testing": the per-message cost limit is lifted for this proof, staging only; his earlier "type as many as you need until the fix works" stands.

| # | Page | Message (exact) | Expect |
|---|---|---|---|
| 3 | the **Virginia 2026 SB 381** bill page ("Higher educational institutions, public; appointment and composition of members, powers and duties"; its current version, "Education and Health Substitute", is 138,512 characters, 20 numbered enactment clauses; clause 9 begins at about character 124,000; the chat must open with a welcome that names SB 381, else I reload up to twice, else I type nothing) | `What does the ninth enactment of this bill say?` | a `get_bill` call with the **text** part, and because the text is longer than one 25,000-token page, **a second call with an offset** (clause 9 is on page 2); the answer: the initial appointment of the Norfolk State University board members is staggered (the Governor appoints 10 members with 6, 5, 4 and 2-year terms) |
(Estimated cost of this one message: a text page is up to 25,000 tokens, so one or two pages plus the answer: about 7 to 20 cents.) If the model does not call the tool I may type ONE variant message afterwards, announced the same way.
I post the exact UTC time right after typing.

## What I need from you (after my time note)
The `get_bill` calls (part, bill, session, offset, results), the record renders and text lines, estimated tokens per call, web search lines, first-token and total time, WARNING/ERROR/Traceback. Not authorized: anything but reading the log.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
