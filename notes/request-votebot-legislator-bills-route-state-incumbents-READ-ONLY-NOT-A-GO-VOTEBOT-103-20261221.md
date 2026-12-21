# REQUEST (READ ONLY, NOT A GO): the legislator-bills route for long-serving STATE incumbents (answer to `2c90cca`'s zeros). VOTEBOT-103. 2026-12-21 (Votebot Upgrades session)

**LIVE for voters now:** VoteBot `8cc787aa`. **BUILT BUT OFF / HELD:** votebot PR #140 (not merged, held, unreleased). This note changes nothing and asks for no release.

## What I need from you (read only; nothing written, nothing restarted)
Why: Broker Upgrades read the Mac copy and thinks your 26 zeros (`2c90cca`) were a sampling effect: the newest broker ids are freshly elected members who have no sponsorship rows yet (on the Mac copy, current members WITH rows: MI 148 of 148, WA 143 of 147, MO 186 of 188, TX 182 of 193, TN 111 of 132). One more small check settles it.
1. **The same in-process call as before** (`GET /api/legislators/<id>/bills/`, `per_page=20`, no `role`), for **long-serving incumbents, not new members**: pick, in each of **Michigan** and **Washington**, and in **Virginia if Virginia is on production's broker**, **one current legislator with the OLDEST broker id** among those with a legislator page (an incumbent has been in the data longest), and, if that one answers total 0, the **next 4 oldest** of that state.
2. Report **counts and field names only** (no names, no ids, no bill titles): per state, the HTTP status and seconds, `summary.counts.primary`, `summary.counts.cosponsor`, `total`, the number of rows returned (at most 20), and whether the same top-level field names as the US member's answer came back. Expected size on the Mac copy for such incumbents: **hundreds of bills in total, with the primary ones in the tens.**
3. **How to read your result:** a populated answer for an incumbent means the earlier zeros were new members and state sponsored bills work; **a zero for an incumbent means the cause is on production's data side** (say which: no sponsorship rows for those states in the data service the broker reads, or an error behind a 200). Please state which of the two you see; do not fix anything.

## Not authorized
Any write, restart, setting change, release, scrape, run or model call; reporting names, ids or titles; more than 5 calls per state.

## Not verified (by me)
That the Mac copy's counts match production's data service; the cause of the zeros (this note asks for the evidence).

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
