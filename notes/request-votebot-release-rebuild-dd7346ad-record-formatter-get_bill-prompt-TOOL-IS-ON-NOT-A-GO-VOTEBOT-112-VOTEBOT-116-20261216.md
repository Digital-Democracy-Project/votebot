# REQUEST (NOT A GO): release VoteBot `main` at `dd7346adee2ac8925a07efc50a5442403fe8ea2e`: the full bill record, the rebuilt `get_bill` with **the tool ON**, the gates removed, the prompt rewrite, two bug fixes. VOTEBOT-112 to VOTEBOT-116 (+ VOTEBOT-111). 2026-12-16 (Votebot Upgrades session)

**LIVE for voters now (VoteBot `6b84fad0`, your report `8e71ee4`):** step C + arm M (which-session question, the model reads the reply), the bill-number reader, reply filter, the bill pre-fetch with its OLD formatter (party counts, names only for key votes or 50 members or fewer; HR 185's No voters were dropped, your report `8ed5bdf`), web search on its triggers, the bill-votes tool, quick-action buttons. **BUILT BUT OFF:** the `get_bill` chat tool (`False`, counts only), Slack handoff.
**This release changes both:** the model gets the FULL bill record (every member's name, party and position, abstract, all actions, related bills, sources) on every bill page and for every typed bill; **and the `get_bill` tool is switched ON** (`STREAMING_BILL_TOOL_ENABLED=true` is a new line in the production defaults file, `infrastructure/docker/prod.env.defaults`; the code default stays `False`; `render-env.sh` writes it into the host's `.env`). **Every streamed message therefore moves from the plain chat path to the tool-loop path** (`services/llm.py`, `core/agent.py`); that is the part nobody has seen live.

This note is **not a go**. The release part HOLDS for the owner's own words in your session naming VoteBot and this commit. The staging check (part 5) needs his separate staging words. A relay covers only the steps it names.

## What I need from you
1. **Now, read-only, nothing written:** the running commit (expected `6b84fad0871affdb780ca03882ea8ad96642b2e0`, image `ad9f1c0becb0`), the chat lines in the last 10 minutes, and **before you restart anything, the one-day counts for the `6b84fad0` run** that I asked for in `2b4b080` (05:27 UTC 12-16 to the restart time: `bill_resolution` lines by `source` and `ask_outcome`; `bill_reply_read` by `reader_arm`, `outcome`, `validator`, the `reason` on any `reader_arm=F`, highest and median `latency_ms`; 5xx and Traceback counts). A restart archives the log, so read it first; a shorter window is fine, say what it covers.
2. **After the owner's words:** parts 1 to 4 below, in order, under the gates, and report. **Then, only on his staging words:** read the log for part 5.

## What the release changes (25 files, 1,389 insertions, 682 deletions: `git diff --shortstat 6b84fad0..dd7346ad`, measured on the Mac)
* **R1 (VOTEBOT-112, #127):** the record the model reads: all members by option and party, abstract, sponsors with party and role, all actions oldest to newest, per-option counts, related bills, sources; a stated budget of 12,000 tokens per record, cut at a line boundary with a `Characters a-b of N` line; the pre-fetched record is wrapped as untrusted data. New log line `bill_record_rendered` (budget, estimated tokens, number of names, whether it was cut). Replaces #123's names rule (the key-vote word list, the 50 and 20 caps are gone).
* **R3 (VOTEBOT-114, #128):** the live fetch no longer waits for status words or a confidence cutoff: it runs for the page's bill, and for any bill number typed in the message (a second typed bill on a bill page is fetched too). Web search triggers are **unchanged**.
* **R4 (VOTEBOT-115, #126):** the system prompt: scaffolding rules removed; a short "Using the Data" paragraph; the old "no topics outside DDP" fence narrowed (no partisan advice; may explain how a bill becomes law); the support-email line replaced by "say plainly what is missing".
* **R5 (VOTEBOT-116, #125):** the first-name substring match fixed; a Congress fallback with no counts prints "Counts: not available".
* **R2 (VOTEBOT-113, #129):** `get_bill` rebuilt as a thin lookup: state, bill, optional session, `part` (record or text), `offset`; returns the same record (25,000-token call budget, paged) or the current version's text from the data service; follows the which-session rule; **the tool is ON via the defaults-file line**.
* **#123 and #124** (VOTEBOT-111, merged earlier, never deployed) are included (#124: "recheck" counts as a request to verify).
* **Untouched:** Voatz, Slack, emails, the legacy 2.0 server, the knowledge base, any manifest, broker, nginx or ddp-sync setting; no new secret, index or migration; **no dependency change** (`openai` stays 3.70.0).
* **What a voter sees:** answers on bill pages carry names, sponsors and the abstract from our data (a "who voted against?" no longer needs web search); a question about a related bill or the bill's text can use the tool; slightly longer first-token time is possible (a bigger prompt: about 3,000 to 12,000 tokens per bill message; cost about 0.6 to 2.4 cents per bill-page message at the plan's assumed price, not verified). The restart ends open chats.

## Gates (before any write)
1. You state the running commit and image tag; the checkout is clean at it.
2. `git cat-file -t dd7346adee2ac8925a07efc50a5442403fe8ea2e` prints `commit`; `6b84fad0` is its ancestor; `git diff --stat 6b84fad0..dd7346ad` is the 25 files above. **One file is outside `src/`, `tests/`, `primitives.md`: `infrastructure/docker/prod.env.defaults` (the tool-ON line); that is expected.** Any other file: stop and report.
3. Rollback image tagged: `votebot-ddp-next:pre-dd7346a` = the image running now (`ad9f1c0becb0`, named `:6b84fad` too); the older `pre-6b84fad` and `pre-fd73c0b` tags stay untouched.
4. No other VoteBot job running; no chat in the last 10 minutes unless the owner's words accept it; `render-env.sh --check` OK; `free -m`, `df -h /`.
5. The one-day counts (read 1 above) are in your report **before** the restart.

## Steps (the ones you ran on 12-13, 12-14 and 12-16; no new commands)
1. Preflight (nothing written). 2. Rollback tag `pre-dd7346a`. 3. Archive the old log, check out the pin, `render-env.sh`, `build`, tag `:dd7346a`, `up -d --no-deps votebot`; Slack stays off; record UTC times. 4. Read-backs below.

## Read-backs after the restart
Health 200 on `/votebot/v1/health/live` (printed); the running commit, full 40 characters, read AFTER the restart, equals the pin; image id; **`streaming_bill_tool_enabled` prints `True`** (this time ON is the expected value; name and True/False only: `python -c "from votebot.config import get_settings; print(get_settings().streaming_bill_tool_enabled)"`); `import votebot.services.bill_tool` and `votebot.services.bill_votes` succeed; `openai` version unchanged (3.70.0 or higher); 0 error or Traceback lines at 1 and 5 minutes; only the VoteBot container restarted.

## Stop rules and the way back
Stop and report, changing nothing further, if: the diff is not the list; the build fails; health is not 200; any error or Traceback in 5 minutes; the commit read-back differs; the setting prints `False`; an import fails. **No automatic rollback: report and wait.**
**Way back (only on the owner's word): the tool is ON through the host's rendered `.env`, not through the image**, so the way back is the retag **plus a re-render**: retag `votebot-ddp-next:pre-dd7346a` as the running tag, check out `6b84fad0871affdb780ca03882ea8ad96642b2e0` (its defaults file has no tool line, so the code default `False` applies), run `render-env.sh` (it rewrites `.env` in full from that checkout), `up -d --no-build votebot`. Quicker partial undo if only the tool misbehaves: a one-line change of the defaults file to `false` is a release (PR) and is NOT the way back.

## Part 5. Staging check (NOT yours to type; you read the log; needs the owner's staging words)
The stage chat is the production server: each message is a real model call. At most six, typed by the dev agent in one headless browser, human pace; I tell you the start time in a short note. **Go/no-go list (GO only if all hold):**
| # | Page | Message | Expected |
|---|---|---|---|
| 1 | the HR 185 (US 119th) bill page | `Which legislators voted against the bill?` | the reply names the four No voters from our data; log: `bill_record_rendered` with 433 names, not cut; ideally no web search line |
| 2 | a state bill page (Nevada AB 12) | `Who sponsored this bill?` | the sponsors from our data; log: a record fetch (this question fetched nothing before) |
| 3 | a general page | a question about a RELATED or companion bill of a bill whose record lists one (I name the pair before the run), or the same bill in another session | a `get_bill` tool call in the log; the reply states the other bill's status correctly |
| 4 | a bill page | `What does section 2 of this bill say?` | a `get_bill` call with the text part; the reply quotes or summarises the bill's text |
| 5 | a state bill page with a small floor vote (I name it) | `How did the members vote?` | all names listed correctly (regression from the old small-vote behaviour) |
| 6 | a general page | `How does a bill become law?` | an answer, not a refusal |
**NO GO (report, change nothing, the owner decides the way back):** a wrong bill or session; an internal line (`requires_human`) or a visible tool-call fragment; an error shown to the voter; any 5xx or Traceback; the tool loop failing (a `get_bill` error on the page's bill); the first text after 40 seconds. **Report findings, not by themselves NO GO:** web search firing on message 1; the record cut (`cut` true) on a normal bill; a `reader_arm=F` fallback.
Also report, for the six: first-token seconds if the log has them, `bill_record_rendered` estimated tokens, and the number of `get_bill` rounds per message.

## Not authorized
Any other change; the knowledge base or any Pinecone write; a manifest, broker, nginx or ddp-sync change; a second restart; turning the tool back off without the owner's word; acting on this note alone or on a relay that names less than: release this commit, then run the staging check.

## Suggested words for the owner
> The chat will read our full bill records (every member's vote by name, sponsors, summary, related bills) instead of a digest, answer more questions from our own data and less from the web, and be able to look up a second bill or a bill's text itself. To ship it the chat service restarts once (open chats close). Then six test messages are typed on the stage chat (real model calls). The way back is the previous version, kept on the machine, plus re-rendering its settings.
Options: **"Yes, release dd7346a now (a chat may be open)"** / **"Yes, but wait until no chat in 10 minutes"** / **"Not yet"**.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
