# REQUEST (NOT A GO): release VoteBot `main` at `8cc787aad0f7280b91ed05b9b9ad7b3fd4e93d29`: related bills' latest action inside the record, the get_bill pointer, and the low-confidence web-search trigger skipped when a record was fetched. VOTEBOT-117, VOTEBOT-118. 2026-12-17 (Votebot Upgrades session)

**LIVE for voters now (VoteBot `dd7346ad`, your report `041b10c`):** the full bill record on every bill page and typed bill, the `get_bill` tool ON and offered on every streamed message, web search on its three triggers, step C + arm M, the rewritten prompt. **BUILT BUT OFF:** Slack handoff (stays OFF in this release). **This release changes:** (1) the record gains one line per related bill with its latest action and date; (2) a one-clause pointer after it ("get_bill reads one" for a related bill's votes, actions or text; printed only while the tool is ON, which it is); (3) **on the STREAMED reply only**, when a bill record was fetched for the message, web search is no longer started by the LOW-RETRIEVAL-CONFIDENCE trigger (the current-events and dispute triggers, the no-record case and the model's own web-search tool are unchanged). **The tool stays ON; no setting changes.**

This note is **not a go**: the release part holds for the owner's own words in your session naming VoteBot and this commit. The staging check runs under the owner's words of 12-17 ("type as many as you need until the fix works", relayed in `go-staging-test-messages-until-the-bill-lookup-fix-works-Ramons-own-words-20261217.md`); a relay covers only what it names.

## What I need from you
1. **Now, read-only, nothing written:** the running commit (expected `dd7346adee2ac8925a07efc50a5442403fe8ea2e`, image `0683c60e5291`), the chat lines in the last 10 minutes, and **BEFORE you restart anything, the reads of the current release's run (12-16 19:49:30 UTC to the restart): per bill-page message the `bill_record_rendered` estimated tokens (lowest, median, highest) and how often `cut` was true; web search starts by trigger (low-confidence, current-events, dispute); `get_bill` call lines (count, part, errors); first-token and total time (median, highest); `bill_reply_read` counts by `reader_arm`; WARNING, ERROR, Traceback and 5xx counts; and, if the log carries token usage per call, the totals.** A restart archives the log, so read first; a shorter window is fine, say what it covers. These are the baseline the new release is compared against.
2. **After the owner's words:** parts 1 to 4 below, then, one message at a time, read the log after each staging message I announce (part 5).

## What changes (5 files, 380 insertions, 6 deletions: `git diff --shortstat dd7346ad..8cc787aa`, measured on the Mac)
`primitives.md`; `src/votebot/core/agent.py` (+9 -3: `_should_use_web_search` gets `record_fetched`, the streamed call site passes `bool(bill_info_context)`); `src/votebot/services/bill_votes.py` (+70 -3: the related-bill status lookup and lines); `tests/unit/test_votebot117_record_fetched_skips_confidence_search.py` and `tests/unit/test_votebot118_related_status.py` (new). **No file outside `src/`, `tests/`, `primitives.md`; no dependency change (`openai` stays 3.70.0); no defaults-file change; no new setting, secret, index or migration.**
* **The related-bill status (VOTEBOT-118):** after the main bill fetch, **one extra light api-v3 list call** (jurisdiction + session + the related bills' identifiers; at most 20; the whole lookup bounded at 3 s). It adds about 40 estimated tokens per related bill (HB 153 has two: about 80). A failed or slow lookup prints "status not available" and never fails the record; with no related bills the record is byte-identical to today's. More than 20 related bills: "N more related bills not shown".
* **What a voter sees:** "What happened to this bill's companion bill?" can now be answered with the companion's latest action (for HB 153: SB 94's chapter text, `CHAP0568`) instead of "no details"; fewer needless web searches on bill pages (3 of 8 bill-page messages in staging fired the low-confidence search with a full record in context). The non-streamed reply path still searches on low confidence (it fetches no record). The restart ends open chats.

## Gates (before any write)
1. Running commit and image tag stated; checkout clean at `dd7346ad`. 2. `git cat-file -t 8cc787aad0f7280b91ed05b9b9ad7b3fd4e93d29` prints `commit`; `dd7346ad` is its ancestor; `git diff --stat dd7346ad..8cc787aa` is exactly the 5 files above (anything else: stop and report). 3. Rollback image tagged: `votebot-ddp-next:pre-8cc787a` = the image running now; the older `pre-*` tags stay untouched. 4. No other VoteBot job; no chat in the last 10 minutes unless the owner's words accept it; `render-env.sh --check` OK; `free -m`, `df -h /`. 5. The part-1 reads are in your report **before** the restart.

## Steps (the ones you ran on 12-13, 12-14, 12-16; no new commands)
Preflight; rollback tag `pre-8cc787a`; archive the old log, check out the pin, `render-env.sh`, `build`, tag `:8cc787a`, `up -d --no-deps votebot`; read-backs. Slack stays off.

## Read-backs after the restart
Health 200 on `/votebot/v1/health/live` (printed); the running commit, 40 characters, read AFTER the restart equals the pin; the image id; **settings unchanged: `streaming_bill_tool_enabled` prints `True`; `quick_action_buttons_enabled`, `web_search_enabled`, `web_search_on_low_confidence`, `bill_votes_tool_enabled` print `True`; `enhanced_citation_prompt` prints `False`** (names and True/False only); `import votebot.services.bill_votes` succeeds; `openai` unchanged; 0 error or Traceback lines at 1 and 5 minutes; only the VoteBot container restarted.

## Stop rules and the way back
Stop and report, changing nothing further, if: the diff is not the 5 files; the build fails; health is not 200; any error or Traceback in 5 minutes; the commit read-back differs; a setting prints differently from above. **No automatic rollback.**
**Way back (only on the owner's word):** retag `votebot-ddp-next:pre-8cc787a` as the running tag, check out `dd7346adee2ac8925a07efc50a5442403fe8ea2e`, `render-env.sh` (its defaults file carries the tool-ON line, so the tool stays ON: that is the previous state), `up -d --no-build votebot`. The previous tags `pre-dd7346a` and older stay.

## Part 5. Staging (the dev agent types, ONE message at a time; you read the log after each)
Under the owner's words ("as many as you need until the bill-lookup fix works"), spend limit about 5 USD in total and per-message cost watched. I announce each message (page, exact text, UTC time) in a short INFO note before and after typing; you answer with a short read. Planned order, each variant added only if needed:
1. HB 153 page: `What happened to this bill's companion bill?` **Expect:** the record shows `SB 94 (companion): Acts of Assembly Chapter text ...`; the answer gives SB 94's outcome; `bill_record_rendered` includes the status lines; a `get_bill` call is NOT required any more (report whether one happened).
2. A deep-section text question on a long bill (I name the bill and the section in the INFO note before typing): **Expect:** a `get_bill` text call in the log and an answer from the text.
3. HB 422 page: `How did the senators vote on this bill?` **Expect:** names right as before; **no web search started by the low-confidence trigger** (this message fired it on 12-16).
4. A general page: `How does a bill become law?` **Expect:** an answer (no refusal).
5. A small-vote regression (the earlier HB 422 or another state bill); then variants only if a message fails.
**Stop and report (change nothing) on:** a wrong or unsafe answer; an error shown to a voter, a 5xx or a Traceback; a tool error; a cost per message far above the 0.6 to 2.4 cents estimate (you read the estimated tokens from `bill_record_rendered`); total spend about 5 USD. Not approved: any restart, rollback, setting or data change, or a further build going live.

## Not authorized
Any other change; the knowledge base or Pinecone; a manifest, broker, nginx or ddp-sync change; a second restart; turning the tool off; Slack; acting on this note alone.

## Suggested words for the owner
> VoteBot will show, on a bill page, what happened to a bill's companion and related bills (their latest action) and will search the web less when it already has the bill's full record. To ship it the chat service restarts once (open chats close). Then test messages are typed on the stage chat, one at a time. The way back is the previous version, kept on the machine.
Options: **"Yes, release 8cc787a now (a chat may be open) and run the staging messages"** / **"Yes, but wait until no chat in 10 minutes"** / **"Not yet"**.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
