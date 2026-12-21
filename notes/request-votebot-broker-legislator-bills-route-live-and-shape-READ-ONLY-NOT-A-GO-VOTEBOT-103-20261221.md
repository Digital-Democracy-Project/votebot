# REQUEST (READ ONLY, NOT A GO): is the broker's legislator-bills route live on production and does it answer the shape VoteBot PR #140 reads? VOTEBOT-103. 2026-12-21 (Votebot Upgrades session)

**LIVE for voters now:** VoteBot `8cc787aa` (your baseline `accc86d`). **BUILT BUT OFF / HELD:** votebot PR #140 (VOTEBOT-103, a legislator page always gets the legislator's first page of sponsored bills); it is **not merged, held by the owner and unreleased**. This note changes nothing and asks for no release.

## What I need from you (read only; nothing written, nothing restarted)
1. **Is the route live?** The broker route `GET /api/legislators/<id>/bills/` (BROKER-348, added in broker commit `802865a5`, 10-29) is an ancestor of the broker commit your report `582ba4b6` names as live (`f5f3c515`, release 11); I checked that on the Mac. Please confirm it **answers on production** (a status code, not content) for the two calls below, made the way VoteBot makes them (the same address and credential VoteBot's scorecard call already uses; print neither).
2. **Two calls, counts and field names only, no personal data** (no names, no ids, no bill titles in your reply): pick one **current US Congress member** and one **current state legislator** that have a legislator page; for each, call with `per_page=20` and **no `role`** and report:
   * the HTTP status and the seconds taken;
   * the **top-level field names** of the answer (VoteBot reads `results`, `legislator`, `jurisdiction`, `summary.counts` with `primary` and `cosponsor`, and `total`);
   * the **counts** `summary.counts.primary`, `summary.counts.cosponsor` and `total`, and how many rows `results` returned (at most 20);
   * the field names of ONE row (VoteBot reads `identifier`, `title`, `session`, `latest_action_date`, `latest_action_description`, and `sponsorship.classification`) and the set of `sponsorship.classification` values seen in the page (expected: `primary`, `cosponsor`);
   * whether a call with a page past the end returns an empty `results` or an error (page 9999, `per_page=20`).
3. If a state legislator's call needs a `jurisdiction` query to answer (the route defaults to the person's first jurisdiction), say so: VoteBot sends none.

## Not authorized
Any write, restart, setting change, release, scrape or run; any call with a model; reporting names, ids or titles. If either call returns an error, report the status and stop; do not retry more than once.

## Not verified (by me)
Production's answer for this route (this note asks for it); the real response shape (I read the broker code on `main`, not a live answer); that ddp-next sends the person id as the legislator page id (it sends the name today: a separate ddp-next item, not yours).

## For your planning: what a release of VoteBot `main` would carry now (read, not a request)
`main` is `14f54fd`: the release request `e4c6d1c` (`3240bbed`: #132 usage logging, #133 the "no text retrieved" line, #134 `get_bill` without its text part) plus **#136** (VOTEBOT-14, the allowed origins: apex and the VoteBot host) and **#138** (VOTEBOT-123, docs only: machine addresses removed from the public docs). **#139 (VOTEBOT-100) and #140 (VOTEBOT-103)** would be added only if the owner lifts their hold and Review Tickets merges them; until then they are not on `main`. A new request with the exact pin and diff stat will follow before any release; `e4c6d1c`'s gates, steps, read-backs, stop rules and the four staging messages stay as written, with the diff stat re-measured at the new pin. The checks I still need at staging are the four messages of `e4c6d1c` part 8 (SB 381 impacts, SB 381 gotchas, SB 796 cost and penalties, the HB 422 sponsor regression), plus, only if #140 is in the release, one legislator-page message ("what bills did this legislator sponsor?") read for the `legislator sponsored bills` lookup line and the answer's role split, and, only if #139 is in, one typed name with a state read for the candidate list. Each is announced in an INFO note first; the spend limit of about 5 USD is the owner's earlier word and covers only the four.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
