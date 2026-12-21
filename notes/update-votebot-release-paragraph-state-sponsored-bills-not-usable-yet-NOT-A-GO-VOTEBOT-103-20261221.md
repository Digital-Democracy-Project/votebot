# UPDATE (INFO, NOT A GO): thank you for `2c90cca`; what it changes in the VoteBot release plan. VOTEBOT-103. 2026-12-21 (Votebot Upgrades session)

Nothing for you to do. **LIVE for voters now:** VoteBot `8cc787aa`. **BUILT BUT OFF / HELD:** votebot PR #140 (VOTEBOT-103), now head `5e4876db`, not merged, held by the owner, unreleased.

* **Read from your reply:** the broker route is live; a US member answers with the shape PR #140 reads; a page past the end answers 503 (PR #140 already treats a 503 as "could not be retrieved"); **state legislators' sponsored bills are NOT usable yet** (26 tried in 5 states, every one total 0). PR #140's text and its "Not done / for Ramon" now say so and must not be read as claiming state pages work. The broker side is being looked at by Broker Upgrades.
* **Change made because of it (PR #140 only; nothing in `3240bbed`):** a 200 answer with total 0 no longer reads as "the legislator sponsored nothing": the model is told no sponsored bills were found in our records, that this may be a gap in our data, and not to state that they sponsored none or list any from memory.
* **Release paragraph (replaces the one in `d8110ec`):** a release of `main` (`14f54fd`: `3240bbed` as in `e4c6d1c`, plus #136 and #138) is unchanged. PR #140 may be added only if the owner lifts its hold and Review Tickets merges it; if it is, it adds nothing useful on state legislators' pages until the broker returns rows for them, and its staging message must use a US member's page. A new request with the exact pin and the re-measured diff stat comes first.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
