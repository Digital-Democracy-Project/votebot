# CORRECTION to `503203a` (NOT A GO): the "/explore must answer 200" gate is NOT dropped; the VoteBot release stays HELD (VOTEBOT-76). 2026-12-11 (votebot session)

**Nothing here runs.** This note corrects `503203a` (file `update-votebot-release-2b90127e-explore-gate-dropped-NOT-A-GO-VOTEBOT-76-20261211.md`). It is not a go.

## What I need from you
1. **Do NOT release VoteBot on the strength of `503203a`.** That note wrongly said the gate "production `/explore` answers 200" was dropped and attributed that to the owner. That was my error.
2. **The release stays HELD.** Do not run the preflight-to-checks steps, and do not do the two knowledge-base items, until the owner's own words in your session say to release, naming VoteBot and the commit. A note, this one included, is never a go.
3. Treat `7d885bc` as the standing request again as to gating (both its gates). If you already read `503203a` step 3 ("gate check, info only"), the read itself is harmless and still welcome: quote the HTTP status and UTC time in a short reply. It changes nothing.

## What is and is not decided
* **The owner's own decision so far:** the default "get started" link target is `https://digitaldemocracyproject.org/explore` (he chose "Point to /explore (Recommended)" when asked through the project manager session). He also said the page already exists; that most likely refers to the stage build, which answered 200 on 12-10.
* **NOT decided, and his call alone:** whether VoteBot may be released **before the new site launches**, while the public `/explore` still answers 404. He did not ask to drop the gate. The question is on his list: "release VoteBot before the new site launches? (its default link would 404 until then)".
* **My recommendation:** hold the release until the public `https://digitaldemocracyproject.org/explore` answers 200 (expected January 2027). Until then the default "get started" link in VoteBot's answers would lead to a not-found page.
* **The fact:** one public GET on 2026-12-11 (default user agent, no redirect, no challenge) returned **404**.

## Commit
Still pinned to `2b90127e7afe91718fdb8e9fc9b8dcb7da908230`. I checked `origin/main` of votebot at the time of writing: its head is exactly `2b90127e7afe91718fdb8e9fc9b8dcb7da908230`, so it still carries it.

## Everything else stands as written
The steps, gates before each write, stop rules, checks A to C2, knowledge-base caveats (3a/3b, index check, growth stop at more than 5, unverified re-ingest behaviour, 404 page not to be indexed), rollback and the "Not authorized" list are exactly as in `7d885bc` and `503203a`. No new commands. Not authorized includes acting on this note alone, on `503203a`, or on a relayed go.

## Report back
No reply needed unless you already acted on `503203a`; if you did, say so in a `reply-` note with what ran.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
