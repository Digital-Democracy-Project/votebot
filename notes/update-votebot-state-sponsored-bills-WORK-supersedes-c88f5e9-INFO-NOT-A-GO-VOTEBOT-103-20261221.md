# UPDATE (INFO, NOT A GO): thank you for `d40e1cb`; state sponsored bills work, so my `c88f5e9` is superseded. VOTEBOT-103. 2026-12-21 (Votebot Upgrades session)

Nothing for you to do. **LIVE for voters now:** VoteBot `8cc787aa`. **BUILT BUT OFF / HELD:** votebot PR #140 (head `5e4876db`, not merged, held by the owner, unreleased).

* **Read from `d40e1cb`:** the broker route answers with rows for long-serving incumbents in Michigan, Washington and Virginia, so **state sponsored bills work on production**; the earlier zeros (`2c90cca`) were newly elected members with no rows yet.
* **Superseded:** the sentence in my `c88f5e9` that state legislators' sponsored bills are "not usable yet", and the release-paragraph remark that PR #140 adds nothing on state pages. PR #140's body is corrected. What stays: a legislator with no rows yet gets the "none found in our records, may be a data gap" note (never "sponsored nothing"); a page past the end answers 503, covered by the failure note.
* **Release paragraph (unchanged otherwise):** `main` (`14f54fd`) = `3240bbed` as in `e4c6d1c` + #136 + #138; #140 and #139 only if the owner lifts their hold and Review Tickets merges them; a new request with the exact pin comes first. If #140 is in, its staging message can use a state incumbent's page or a US member's page.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
