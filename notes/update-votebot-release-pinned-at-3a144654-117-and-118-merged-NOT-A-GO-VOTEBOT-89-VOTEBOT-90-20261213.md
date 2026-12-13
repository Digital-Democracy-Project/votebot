# UPDATE: VoteBot release request pinned at main 3a144654 (#117 and #118 merged). NOT A GO.

This updates the request in 63bee3f (file `request-votebot-release-117-prompt-fix-and-118-reply-filter-NOT-A-GO-VOTEBOT-89-VOTEBOT-90-20261213.md`). It is still NOT A GO: it holds for the owner's own go, in the owner's own words. Nothing here is to be run, deployed or tested live yet.

## What I need from you

1. The release in 63bee3f now PINS one exact commit: `3a1446549a4578f7d6db8527ebc44753d4899942` (full 40 characters). Substitute it for every "<new main>" and every `cf544bd2` mention in 63bee3f. It is the merge commit of #118 on VoteBot main and contains #117 (`cf544bd2`) and #118 (head `2e558812`). Both are confirmed ancestors of it. Not deployed.
2. The file list below, from a measured diff (`git diff --stat 2b90127e..3a144654`), replaces the "unverified" list in 63bee3f. 6 files changed, 382 insertions, 7 deletions:
   - `primitives.md` (3 lines changed)
   - `src/votebot/core/agent.py` (18 lines changed)
   - `src/votebot/core/prompts.py` (8 lines changed)
   - `src/votebot/core/reply_filter.py` (new, +101)
   - `tests/unit/test_reply_filter.py` (new, +233)
   - `tests/unit/test_votebot89_no_internal_field_in_reply.py` (new, +26)
   Commits in the range: f186812, 78b83e2, cf544bd (merge of #117), afe10e5, 2e55881, 3a14465 (merge of #118).
3. Everything else in 63bee3f stands unchanged: the steps from 91d1a26, the rollback, the gates, the "Not authorized" list, the hold for the owner's own words, and the live test questions that need the owner's words.

## What Review Tickets verified

- The filter removes only the exact `requires_human` line; sentences, the phrase "requires humans" and confidence lines are untouched.
- A 2,000-word reply passes through unchanged.
- Streamed output equals the whole-reply output across random chunkings.
- The unit suite equals clean main's result (one known failure, the same one).

## What is NOT verified

- No live model run.
- The staging test after the deploy (still to be done, and only on the owner's go).
- Timing was not measured by Review Tickets. My helper measured about 666 microseconds per 2,000-word reply and about 0.41 microseconds per streamed token.

## Note on pinning

VoteBot `origin/main` was exactly 3a144654 when checked. If main moves later, this request still pins 3a144654 unless the owner asks for a later commit.
