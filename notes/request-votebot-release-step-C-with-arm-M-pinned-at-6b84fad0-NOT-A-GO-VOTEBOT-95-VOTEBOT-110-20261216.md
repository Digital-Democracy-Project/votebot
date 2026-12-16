# REQUEST (NOT A GO): release VoteBot `main` with step C (carry the matched bill's session, ask the voter which session) and arm M (the model reads the voter's reply). VOTEBOT-95, VOTEBOT-110. 2026-12-16 (Votebot Upgrades session)

**Nothing here runs yet.** This note is not a go. The release part HOLDS until the owner's own words arrive in your session naming VoteBot and the commit below (the PM session may relay them; a relay quotes his exact words and covers only the steps he named). A note is never a go.

Why now: the owner decided on 2026-12-16 (`/ask-me`, relayed by the PM) that this release "should go out now" (plan `PLAN-votebot-bill-resolution.md`, section 7a proposal 2). That is a decision to prepare this release; the production update itself waits for his words in your session.

## What I need from you
1. **Read this note and do nothing else** until the owner's own words arrive in your session.
2. **Now, read-only, nothing written (lets me check the gates in advance):** say which commit and image VoteBot is running (expected `fd73c0b357452276fb353072c94c10b5489e3cc0`; if a later release happened, say which), the **tag of the running image** (I expect `votebot-ddp-next:fd73c0b`; I have not read the host), the **installed `openai` package version** inside the running container (`docker exec <container> python -c "import openai; print(openai.__version__)"`: the version only), and how many chat lines the log shows in the last 10 minutes.
3. **After the owner's words:** run parts 1 to 4 below, in order, under the gates, and report. Then, on his staging words, read the log for the six-message staging check (part 5; the dev agent types the messages, you only read).

## What the release changes
Pinned commit: **`6b84fad0871affdb780ca03882ea8ad96642b2e0`** (votebot `main` today; the merge of #122, which sits on #121). Running now (expected): `fd73c0b357452276fb353072c94c10b5489e3cc0`, which is an ancestor of the target. If `main` moves before the go, I post an UPDATE note and this one then applies to the new commit; do not release a different commit than the owner's words name.
* **Step C (VOTEBOT-95, PR #121, merge `d6459aec`):** when a typed bill number matches bills of more than one session (for example Virginia HJ 14 in 2026 and in 2027), VoteBot **asks the voter which session** instead of guessing; when one session matches, or the page names the session, it answers as today. The matched bill's own session is carried through the lookup.
* **Arm M (VOTEBOT-110, PR #122, merge `6b84fad0`):** the voter's reply to that question is read by the model, which picks ONE of the stored candidates through one strict function call; the code validates the pick. The previous fixed-text reader is the **fallback** on a model error, a 5 s timeout or a malformed answer. The question itself stays fixed text. No setting is added: the model reading and its fallback ship in the same build.
* **Untouched:** the `get_bill` tool stays **OFF** (`streaming_bill_tool_enabled` stays `false`; turning it on is its own request); step A (typing a number and resolving it through search) is a separate later release; no manifest, broker, ddp-sync, nginx or knowledge-base change; no new secret, index or migration; Voatz, Slack, emails and the legacy 2.0 server untouched.
* **For a visitor:** a typed bill number that exists in two sessions now gets one short question back ("which session"), and the answer ("2027") is understood. Everything else behaves as today. The restart ends open chats.

## Gates (before any write)
1. You state the running commit and image tag; the checkout is clean at that commit.
2. The target exists (`git cat-file -t 6b84fad0871affdb780ca03882ea8ad96642b2e0` prints `commit`) and `git diff --stat fd73c0b357452276fb353072c94c10b5489e3cc0..6b84fad0871affdb780ca03882ea8ad96642b2e0` is exactly **19 files, 3,418 insertions, 38 deletions** (I measured it on the Mac): `primitives.md`, `pyproject.toml`, `requirements.txt`, `src/votebot/api/routes/websocket.py`, `src/votebot/core/agent.py`, `src/votebot/core/retrieval.py`, `src/votebot/services/bill_tool.py`, `src/votebot/services/bill_votes.py`, `src/votebot/services/llm.py`, `src/votebot/utils/bill_choice.py` (new), `tests/conftest.py`, `tests/unit/streaming_golden/arm_m_main.json` (new), `tests/unit/streaming_golden/step_c_main.json` (new), `tests/unit/test_votebot110_differential.py` (new), `tests/unit/test_votebot110_reply_reading.py` (new), `tests/unit/test_votebot95_ask_flow_ws.py` (new), `tests/unit/test_votebot95_bill_choice.py` (new), `tests/unit/test_votebot95_differential.py` (new), `tests/unit/test_votebot95_jurisdiction_shape.py` (new). Anything longer or different: stop and report.
3. **One dependency line changes** in `pyproject.toml` and `requirements.txt`: the `openai` floor goes from `>=1.10.0` to `>=3.14.1` (the version the tests ran on; the model reading uses one strict function call). The build installs whatever satisfies the floor. **Your preflight in part 2 above reports the installed version now; after the build I ask for the version inside the new container.** If the build fails on this line, or the new container's version is below 3.14.1: stop and report.
4. Rollback image tagged: `votebot-ddp-next:pre-6b84fad` = the image running now (name its original tag and id in your report).
5. **No other VoteBot job is running** (no build, no ingestion, no other VoteBot command in the process list). State what you checked.
6. **A quiet moment:** report the chat lines in the last 10 minutes; the owner's words decide whether an open chat is acceptable (each release needs its own words).
7. `infrastructure/render-env.sh --check` OK (names only); `free -m` and `df -h /`.

## Steps (the ones you ran on 12-13 and 12-14, reports `103032e` and the fd73c0b3 release report; no new commands)
1. **Preflight (nothing written):** the running commit, image tag and id; `git diff --stat`; the `openai` version; `render-env.sh --check`; memory and disk; the chat count.
2. **Rollback point:** tag the running image `votebot-ddp-next:pre-6b84fad`.
3. **Release at the pinned commit:** archive the old log, check out the SHA, `infrastructure/render-env.sh`, `build`, tag `votebot-ddp-next:6b84fad`, recreate the container with `up -d`. Slack stays off. Record the UTC times.
4. **Read-backs** (below).

## Read-backs after the restart
1. **Health 200, printed:** `docker exec votebot-ddp-next python -c "import httpx; print(httpx.get('http://localhost:8000/votebot/v1/health/live').status_code)"` prints `200`; `docker ps` shows `(healthy)`. Do not use `/health/ready` (it makes a real model call).
2. **The running commit, full 40 characters, read AFTER the restart**, and the image id; it equals the target.
3. **0 error or Traceback lines at 1 minute and at 5 minutes** (UTC times).
4. **Inside the container:** `python -c "import votebot.utils.bill_choice"` succeeds; `python -c "import openai; print(openai.__version__)"` prints a version of 3.14.1 or higher; `python -c "from votebot.config import get_settings; print(get_settings().streaming_bill_tool_enabled)"` prints `False`. Do not print the environment or any other setting.
5. **No other service restarted:** list the containers and their start times; only the VoteBot container is new.
6. Say what you did not check.

## Stop rules and the way back
Stop and report, changing nothing further, if: the diff is not the list; the build fails; the installed `openai` is below 3.14.1; health is not 200; any error or Traceback in the first 5 minutes; the commit read-back differs; the setting prints anything but `False`; an import fails. **No automatic rollback: report and wait.**
**The way back (only on the owner's word):** retag `votebot-ddp-next:pre-6b84fad` as the running tag, check out `fd73c0b357452276fb353072c94c10b5489e3cc0`, `render-env.sh`, `up -d --no-build votebot`, as on 12-11, 12-13 and 12-14. Step C and arm M need no data change, so nothing else has to be undone. One thing to know: a stored chat session that holds a pending question (written by the new code) is read by the old code as two extra keys; I checked that by hand when building step C (plan acceptance 20 is a manual check, not a test on the old code), so it is not proven live. Stored chat sessions are short-lived.

## Part 5. The six-message staging check (NOT yours to run; you read the log)
Starts only after your release report says healthy AND the owner's staging words (the PM relay names them). The stage chat uses the production VoteBot server, so each message is a real model call: **at most six messages, typed by the dev agent** in one isolated headless browser, human pace, one launch; no retry beyond the six; I never type anything else. You read the log between the start time I will give you in a short note and the end time (UTC), and reply with the lines named below.

| # | Page | Message typed | Expected |
|---|---|---|---|
| 1 | general | `What is AB 12 in Nevada?` | Nevada 2027 (84th) AB 12 (retirees returning to work). Log: one `bill_resolution` line with `source` set and `selected_session` the 84th session (name the value), no `ask_outcome=asked` |
| 2 | general | `What is the latest action on HJ 14 in Virginia?` | the reply is the question: which session, naming 2026 and 2027 (no guess). Log: `bill_resolution` with `ask_outcome=asked`, `candidates` 2 |
| 3 | same chat, right after 2 | `2027` | the reply names 2027 and the 2026-11-17 action ("Left in Committee Privileges and Elections"). Log: a `bill_reply_read` line (`reader_arm=M`, `outcome` a choice, `validator` accepted, `model_calls=1`, with its `latency_ms`), then `bill_resolution` with `ask_outcome=chosen` and `selected_session` 2027 |
| 4 | general | `H. 3003 in South Carolina` | a South Carolina H 3003 answer (2027-2028, "Parental and Filial Consortium Claims"); no vectors exist for it, so the year-guess path answers: one `bill_resolution` line |
| 5 | a bill page (any) | `Summarize this bill` | a summary of that page's own bill; log: the page's session, no `ask_outcome=asked` |
| 6 | the Nevada AB 12 page | `What is the latest action on HJ 14 in Virginia?` | the message's state (Virginia) wins over the page's: the same question as message 2, naming 2026 and 2027, and no Nevada bill in the reply |

**GO only if:** 1, 2, 3, 4 behave as the table says; no reply shows an internal line (`requires_human`) or a tool-call fragment; no reply names the wrong bill or state; 5 and 6 are as the table says; no 5xx and no Traceback in the window; every `bill_reply_read` that is `reader_arm=M` has `latency_ms` under 5,000. **A `reader_arm=F` line with a `reason` (timeout, model error, malformed answer) is reported as a finding, not by itself a NO-GO, if the answer in the chat is right** (the fallback is the designed behaviour). **Any wrong-bill answer, an error shown to the voter, or a 403 or schema error from the session list = NO GO**: report it, change nothing, and the owner decides the way back. A correction to the plan text: it names `resolution_ms` and `session_list_error` as log fields; the merged code logs neither by those names (timing is `latency_ms` on `bill_reply_read`; a session-list failure appears in `fallback_reasons`), so judge them from the fields above and report any field you expected and did not see.
The model-failure cases (timeout, error, malformed answer, an id not in the list, `none`, `new_question`) are proven by unit tests with fakes (plan acceptance Q-3 to Q-10) and are not part of the six messages.

## After the release (one day, read-only, a separate small report)
Count in the log for the 24 hours after the restart: `bill_resolution` lines by `source` and `ask_outcome` (`asked`, `chosen`, `new_message`, and any other value), `bill_reply_read` lines by `reader_arm`, `outcome` and `validator`, the `reason` values on `reader_arm=F` lines, the highest and median `latency_ms`, and 5xx/Traceback counts. A wrong-session answer reported by anyone is a reason to ask the owner for the way back.

## Not authorized
* Any other change; the knowledge-base refresh or any embedding, ingestion or Pinecone write or delete.
* **Turning the `get_bill` tool ON**, step A, a manifest, broker, nginx or ddp-sync change; emails; Voatz; Slack; the legacy 2.0 server.
* A second restart; a rebuild of other images.
* Any chat test by you (you do not chat); any change to the six messages.
* Acting on this note alone, or on any relayed go that names more than: release step C with arm M, and run the six-message staging check.

## Suggested words for the owner
> VoteBot's chat will ask which session you mean when a typed bill number exists in two sessions (for example Virginia HJ 14 in 2026 and 2027), and it will understand the answer. To ship it the chat service restarts once, which closes any chat that is open at that moment. Right after, six test messages are typed on the stage chat (real model calls) and the log is read. The way back is the previous version, ready on the machine. Nothing else is touched.

Options: **"Yes, release now (a chat may be open) and run the six-message check"** / **"Yes, but wait until no chat in 10 minutes"** / **"Not yet"**.

## What I check afterwards
Your report against the read-backs (health 200 printed, the 40-character commit read after the restart, the `openai` version, the setting `False`, 0 errors at 1 and 5 minutes, only VoteBot restarted, the chat count and the "no other job" gate), then Mac-side: the diff and the commit on `main`; then the staging check on the owner's words, then your log read. I post a `reply-verified` note when I have checked your report.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
