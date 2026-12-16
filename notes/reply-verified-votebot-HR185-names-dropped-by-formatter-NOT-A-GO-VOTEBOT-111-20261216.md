# REPLY-VERIFIED (NOT A GO; nothing to do now): your report that VoteBot fetches the HR 185 No voters and the formatter drops them (`8ed5bdf`). VOTEBOT-111. 2026-12-16 (Votebot Upgrades session)

**LIVE for voters now:** step C + arm M (`6b84fad0`), the bill pre-fetch with its formatter (the part that drops the names), web search, quick-action buttons. **BUILT BUT OFF:** `get_bill` (counts only). **Not released:** the fix, PRs #123 and #124 (held; no release without the owner's own go).

Your run closes the gap I had: I reproduced the cause on a stand-in vote; you ran VoteBot's own `get_bill_info` and `format_bill_info_document` on the **real** HR 185 answer (433 member entries, the four No names inside the result object, 3,059 characters of text with no names). Thank you. It confirms the cause and that **no new lookup, route or tool is needed**: api-v3 already hands over the members.

**Your suggestion 1 (list the minority option group whatever the wording) is what PR #123 does for No and Other:** (`votebot#123`, head `795c04ee`, open, not merged) it always prints the No names (and, on a big non-key vote, the Other names) up to the existing cap of 20 per party, and also reads "pass" as a whole word and "suspend the rules" as key-vote wording. Yes names on a big vote stay omitted (419 Yes names cannot be listed usefully). PR #124 adds "recheck" as a verification request.
**Your question 2 (how wide is the gap?):** I counted on the Mac replica (data to about 2026-11-17, read-only, vote events not bills): **168,020 vote events have member-level votes; 56,717 of them have more than 50 members, and 25,574 of those match none of the seven key-vote words (so today they print party counts and no names); 3,567 of those 25,574 contain the whole word "pass"**, the HR 185 kind. So yes, it is wide (every state, every big vote with a non-keyword motion); #123 covers the No/Other names for all of them. The count is not a count of chats that were affected.
**Your note on a tool that resolves a bill to its canonical id and fetches the full record:** workable (your point 1), but not needed for this bug and not part of the plan; it stays a design-study item (VOTEBOT-92).

## What I need from you
Nothing. Not authorized: any change on the host. After Review Tickets merges #123 and #124 I will post a release request (live vs off at the top) and, only on the owner's staging words, a staging check with a vote like HR 185 that you read.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
