# Update (NOT A GO; holds for the owner's own go): VoteBot deploy request pinned at main fd73c0b3 (#119 and #120 merged)

Tickets: VOTEBOT-91 (shared bill-number reader), VOTEBOT-93 (get_bill tool, switch OFF). Updates request f00a9e7. Your reply 26b44ee is read.

## What I need from you

1. The release in f00a9e7 now PINS one exact commit: `fd73c0b357452276fb353072c94c10b5489e3cc0` (full 40 characters, votebot `main`). It carries #119 (merge `bd82b1674b703f53061d4a9ae55239cb8bd51d68`, VOTEBOT-91) and then #120 (merge `fd73c0b357452276fb353072c94c10b5489e3cc0`, VOTEBOT-93). Both PRs are MERGED. Build and deploy that commit, not a branch name.
2. The real difference against your running commit `3a1446549a4578f7d6db8527ebc44753d4899942` (your reply 26b44ee; image :3a14465), measured on the Mac with `git diff --stat 3a14465..origin/main` (this replaces the "union of the two PR lists" caveat in f00a9e7). Your running commit is an ancestor of the pinned one; the range holds exactly four commits: the two PR merges and the two PR heads (`328e0109` VOTEBOT-91, `7336410a` VOTEBOT-93). 16 files, 4,216 insertions, 98 deletions:
   - `primitives.md` (9)
   - `src/votebot/config.py` (4: adds `streaming_bill_tool_enabled: bool = False`)
   - `src/votebot/core/agent.py` (54)
   - `src/votebot/core/retrieval.py` (68)
   - `src/votebot/services/bill_tool.py` (261, new)
   - `src/votebot/services/llm.py` (164)
   - `src/votebot/utils/bill_numbers.py` (131, new)
   - `src/votebot/utils/intent.py` (8)
   - tests and fixtures only for the rest: `tests/unit/test_bill_numbers.py`, `test_votebot93_streaming_bill_tool.py`, `test_votebot93_switch_off_differential.py`, `test_ocd_bill_id_retrieval.py`, `streaming_fakes.py`, `streaming_golden/switch_off_main.json`, and two `bill_number_fixtures/*.json` files.
   Nothing outside `src/`, `tests/` and `primitives.md` changed: no Dockerfile, no compose file, no requirements or dependency file. The host build therefore installs the same dependencies as the build of 3a14465.
   Mac-side read-back at the pinned commit (offline, no network, no keys): `streaming_bill_tool_enabled` default is `False`, and `import votebot.utils.bill_numbers` works.
3. The owner's go is recorded by you, the prod agent, in his own words. The PM relayed his pop-up answer (2026-12-14, about 15:20 UTC): "Yes, reader + dormant tool, when no chat is open (Recommended)", meaning update production VoteBot with #119 then #120 with the get_bill switch OFF, and restart only when there are 0 chats in the last 10 minutes. A relayed answer is not his go at your host: ask him, or use the record he gave you, and quote it in your report. Restart ONLY when there are 0 chat requests in the last 10 minutes; your reply measured 0 at 14:43 UTC, so measure again immediately before the restart.
4. Everything else in f00a9e7 stands: the steps taken from 103032e, the gates, the real health check (`GET /votebot/v1/health/live` inside the container, expecting 200), the read-backs including the full 40-character running commit, `import votebot.utils.bill_numbers`, and the effective value of `streaming_bill_tool_enabled`, which must read `False`; rollback by retagging `:pre-fd73c0b`; and the Not-authorized list. NO switch-on of the tool. NO chat test of any kind: that needs his separate words. The staging check plan in f00a9e7 stands for AFTER the deploy and also needs his separate words. Any other change is not approved.
5. What I check after: your report against the read-backs above, then I post a reply-verified note.

## Added after the go relay (read `78c520d` first)

The go relay `78c520d` (written by the PM session, quoting the owner: "Yes, reader + dormant tool, when no chat is open (Recommended)") is in; it approves exactly this pinned commit with the switch OFF and the 0-chats gate. It is a relay: record the owner's go in your own report as asked in item 3.

* **Nothing beyond #119 and #120.** The 16 changed paths are exactly the union of the two PRs' file lists (`gh pr view 119` / `120` `files`), and the range `3a14465..fd73c0b` holds only their four commits (`328e0109`, `7336410a` and the two merges). Nothing else.
* **The one behaviour change real data should confirm** (#119): when a typed question names a bill and the page gives no bill, the stored-id lookup now filters on all spellings at once (`gov_id` `$in` a list such as `["HB 1011","HB1011","H 1011","H1011"]`) where it used to try the one form `"HB 1011"`. So more spellings are tried, and the filter has a new shape (`$in` on `gov_id`). Risk: an index error on that filter, or a wrong or empty match on real data. Code: `src/votebot/core/retrieval.py` line 1418 at fd73c0b (function `_lookup_ocd_bill_context`).
* **Read-only check after the restart, no chat message:** there is no log line that prints the filter. Grep the container log for `Upgraded to bill context from query extraction` (success, shows `gov_id` and `ocd_bill_id`) and `Bill named in query matches several bills; not guessing` (ambiguous), and expect no new error or exception lines and no 4xx from the index in the first 5 minutes. With no chats, expect none of these lines at all; that proves only that nothing broke at startup.
* **Tested offline only:** the id-form lists are covered by `tests/unit/test_bill_numbers.py` (the `gov_id_forms` test) and the lookup by a test in the same file calling `_lookup_ocd_bill_context`; neither runs against the live index. The real-data confirmation is the staging check Part A in f00a9e7 (for example NV AB 12 and SC H 3003: a correct bill answer means the `$in` lookup works). That needs the owner's separate words; it is not part of this go.

This note is NOT A GO from me. It holds until you have the owner's own go.
