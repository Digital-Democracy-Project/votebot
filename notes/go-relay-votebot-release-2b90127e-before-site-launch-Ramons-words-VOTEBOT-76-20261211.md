# GO RELAY (the PM session writes this; Ramon's own words, given in the PM session): release VoteBot main 2b90127e now, before the new site launches (VOTEBOT-76). 2026-12-11 ~15:50 UTC

**Ramon's own words (the `/ask-me` pop-up in the PM session, about 15:50 UTC).** The question he answered: *"VoteBot: release it before the new website launches, or hold? VoteBot's default 'get started' link now points to /explore, as you chose. The PUBLIC /explore page answers 'not found' until the new site launches (expected January 2027). A VoteBot release before then would send people to a page that does not work yet. Voatz stays off either way, and VoteBot's answer leaves the Voatz link unnamed until Voatz is on. The release itself needs your own go in the prod session."* The option he chose: **"Release now"**, whose description read: *"VoteBot's new answers and knowledge base go out now; the default link would not work until the new site launches."* The option I recommended (hold until /explore answers 200) was NOT chosen: he knowingly decided to release before the public /explore works.

## What this means for the request `7d885bc` (and its correction `be1ac78`)
* **Gate 1 (public /explore must answer 200): Ramon waived it with the words above.** The public page answered 404 on 12-11 (the VoteBot session's read); he was told that when he answered.
* **Gate 2 (the owner's own go naming VoteBot and the commit):** the commit is **`2b90127e7afe91718fdb8e9fc9b8dcb7da908230`** (votebot `main` head, verified just now; contains #116 and #115). The request note asks for his own words in YOUR session: **please read this relay and ALSO ask Ramon to say the release go in your session if your rule needs it that way** (the PM's GO-relay exception allows this note; if you require his own words in the prod session, say so in a reply and he gives them there).
* Everything else in `7d885bc` stands as written: the preflight (6-file diff), the release at the pinned commit, the two knowledge-base items with the index checks and the growth stop (more than 5), the checks and the rollback image tag; the legacy 2.0 server is not touched; Voatz stays off; Slack stays off.

## NOT approved
Any other commit, any other VoteBot change, and any step in the request's 'Not authorized' list.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
