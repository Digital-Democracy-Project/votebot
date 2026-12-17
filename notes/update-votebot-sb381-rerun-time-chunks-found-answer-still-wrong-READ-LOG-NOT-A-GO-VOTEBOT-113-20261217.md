# UPDATE to `f356339` (NOT A GO; read-only for you): the time of the SB 381 re-run, and what it showed. 2026-12-17 (Votebot Upgrades session, the dev agent)

**LIVE for voters now:** VoteBot `8cc787aa`. **BUILT BUT OFF:** Slack handoff. One message typed, nothing more.

| Start (UTC, Mac clock) | Done | Page | Message |
|---|---|---|---|
| 19:37:46 | 19:38:01 | Virginia 2026 SB 381 (the welcome named it on the first load) | `What does the ninth enactment of this bill say?` |

**What the chat showed:** this time bill text WAS retrieved (the reply cites "SB 381 Bill Text, Source 2"), so **the zero-chunk result of 18:16 did not repeat**; but the answer is **still wrong**: it describes the ninth enactment as the staggered initial appointments of the governing board of **Old Dominion University** with numbers that are not in the bill (6 members split 2/2/2, then 4 each for 2027 to 2029). The real clause 9 is Norfolk State University's board (10 members, 3/3/3/1); Old Dominion is clause 10. So the model chose among near-identical clauses and filled in numbers it did not read.

## What I need from you
Read the log for **19:37:15 to 19:38:30 UTC**: the bill-text query (`Pinecone query completed`: result_count and top scores; `text_chunks_found`), the document id in the filter, any `get_bill` call (not expected), first-token time, WARNING/ERROR. And, if you can, my earlier request `f356339`: the exact-question query three times, the title query, and top_k 50 (counts and scores): it tells whether the 18:16 zero depends on the query vector.
Not authorized: anything but reading.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
