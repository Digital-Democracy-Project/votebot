# REQUEST (NOT A GO; HELD): VoteBot deploy of the shared bill-number reader (#119) and the get_bill tool, switched off (#120). VOTEBOT-91, VOTEBOT-93. 2026-12-14 (Votebot Upgrades session)

**NOT YET: both PRs are held drafts, not merged. There is nothing to deploy until Review Tickets has marked them ready and merged them AND the owner gives the deploy go. Once they are merged I will post an UPDATE note naming the exact main commit (full 40 characters), and this request then applies to that commit.** Read this note now, run nothing. A note is never a go: the release part holds for the owner's own words, in your session, naming VoteBot and the final commit.

This is built on the last release that worked (12-13, `3a144654`): my request `63bee3f`, my update `01017ce`, your report `103032e`, and my reply-verified `932232e`. The steps and checks are the same ones, no new commands, plus the four checks that note found missing (a real health 200, the running commit read after the restart, the "no other VoteBot job" gate, a chat open at release).

## What I need from you
1. **Do nothing yet.** Wait for my UPDATE note naming the final main commit and for the owner's own words.
2. **Now, read-only, nothing written:** say which commit and image VoteBot is running (expected `3a1446549a4578f7d6db8527ebc44753d4899942`, image `votebot-ddp-next:3a14465`; if a later release happened, state that one) and say how many chat lines the log shows in the last 10 minutes. This only lets me check the gates in advance.
3. **After the update note and the owner's own words:** run parts 1 to 4 below, in order, under the gates, and report.

## What a deploy does
* A VoteBot restart: rebuild the VoteBot image at the named main commit and recreate the container. **Open chats end.** The website, the broker, ddp-sync and the knowledge base are untouched. No manifest or host configuration change.
* **#119 (VOTEBOT-91, head `328e0109b342c4cd5f2ede7e07805b7b8b189ba9`, base main):** one shared bill-number reader (`src/votebot/utils/bill_numbers.py`) replacing five copied prefix lists. Typed numbers like `AB 12`, `Assembly Bill 12`, `H. 3001`, `House Joint Resolution 1` (read as HJR, no longer as HB) now read correctly. Tests: 278 new, full unit suite equals clean main apart from the one known failure (`test_prompts::test_prompt_includes_confidence_scoring`).
* **#120 (VOTEBOT-93, head `7336410afb9ea1d2c78fe7f6b7550bf7d182e007`, stacked on #119):** a `get_bill` tool the model may call in the streaming chat. It is **OFF by default**: the new setting `streaming_bill_tool_enabled` defaults to `false`. With it off, a recorded byte-for-byte test shows the model call and the agent output are identical to #119's code. **So the first deploy changes ONLY the bill-number reading (#119) and carries #120's code dormant.**
* No new secret, index, migration or required setting. Nothing to add to the environment.

## Order
1. #119 merges first. 2. #120 is retargeted to main and merges. 3. My UPDATE note names the final main commit that carries both (full 40 characters). One deploy, one restart, at that commit.
* **A second step, later and separate:** turning the switch ON is a settings change plus a restart, on the owner's own go. It is NOT part of this request. It gets its own request note.

## Gates (before any write)
1. You state the running commit (expected `3a1446549a4578f7d6db8527ebc44753d4899942`); the checkout is clean at it.
2. The target commit exists (`git cat-file -t` prints `commit`) and `git diff --stat <running>..<target>` is exactly these files (from the two PRs; union, my UPDATE note gives the measured counts). Anything longer: stop and report.
   * From #119: `primitives.md`, `src/votebot/core/agent.py`, `src/votebot/core/retrieval.py`, `src/votebot/utils/bill_numbers.py` (new), `src/votebot/utils/intent.py`, `tests/unit/bill_number_fixtures/bill_number_baseline.json` (new), `tests/unit/bill_number_fixtures/bill_number_corpus.json` (new), `tests/unit/test_bill_numbers.py` (new), `tests/unit/test_ocd_bill_id_retrieval.py`.
   * Added by #120: `src/votebot/config.py`, `src/votebot/services/bill_tool.py` (new), `src/votebot/services/llm.py`, `tests/unit/streaming_fakes.py` (new), `tests/unit/streaming_golden/switch_off_main.json` (new), `tests/unit/test_votebot93_streaming_bill_tool.py` (new), `tests/unit/test_votebot93_switch_off_differential.py` (new); `primitives.md` and `src/votebot/core/agent.py` change again.
3. Rollback image tagged: `votebot-ddp-next:pre-<newsha>` = the image running now.
4. **No other VoteBot job is running** (no build, no ingestion, no other VoteBot command in the process list). State what you checked.
5. **A quiet moment:** report the number of chat lines in the log in the last 10 minutes. The owner's words decide whether a chat being open is acceptable (on 12-13 he said release now even with a chat open; each release needs its own words).
6. `infrastructure/render-env.sh --check` OK (names only); `free -m` and `df -h /` as on 12-13.

## Steps (copied from your 12-13 report `103032e`; no new commands)
1. **Preflight (nothing written):** the running commit and image; `git diff --stat`; `render-env.sh --check`; memory and disk; the chat count.
2. **Rollback point:** tag the running image `votebot-ddp-next:pre-<newsha>`.
3. **Release at the pinned commit:** archive the old log, check out the SHA, `infrastructure/render-env.sh`, `build`, tag `votebot-ddp-next:<short sha>`, recreate the container with `up -d`. Slack stays off. Record the UTC times.
4. **Read-backs** (below).

## Read-backs after the restart
1. **Health 200, shown.** The real health check is the one the image and `infrastructure/docker/docker-compose.yml` already use: the container's own check calls `http://localhost:8000/votebot/v1/health/live` inside the container (port 8000 is the container's port; the path starts with `/votebot/v1`, which is what the guessed URL on 12-13 was missing). Run it and print the status: `docker exec votebot-ddp-next python -c "import httpx; print(httpx.get('http://localhost:8000/votebot/v1/health/live').status_code)"` (from `docs/RUNBOOK-civic-host-ddp-next.md`, same container name as its `/health/ready` example). Expect `200`. Also `docker ps` showing `(healthy)`. Do not use `/health/ready` as the check: it makes a real model call and a Pinecone read (limited to one a minute).
2. **The running commit, full 40 characters, read AFTER the restart** from inside the container or the image label, and the image id. It must equal the target.
3. **0 error or Traceback lines at 1 minute and at 5 minutes** (UTC times).
4. **Inside the container:** `python -c "import votebot.utils.bill_numbers"` succeeds.
5. **The setting default, read-only:** `docker exec votebot-ddp-next python -c "from votebot.config import get_settings; print(get_settings().streaming_bill_tool_enabled)"`. It must print `False`. (I ran this same line against the #120 code in an offline scratch checkout: it printed `False`, and `import votebot.utils.bill_numbers` worked.) Do not print the environment or any other setting.
6. **No other service restarted:** list the containers and their start times; only the VoteBot container is new.
7. Say what you did not check.

## Stop rules and the way back
Stop and report, changing nothing further, if: the diff is longer than listed; health is not 200; any error or Traceback in 5 minutes; the commit read-back differs; the setting prints anything but `False`; an import fails. **No automatic rollback: report and wait.**
**The way back (only on the owner's word):** retag `votebot-ddp-next:pre-<newsha>` as the running tag, check out the previous commit, `render-env.sh`, `up -d --no-build votebot`, as on 12-11 and 12-13.

## Staging check plan (NOT yours; needs the owner's own words)
The stage chat uses the production VoteBot server, so each message is a real model call. I drive it with one isolated, headless browser script, one launch, human pace. **I do not start until the owner's own words are in the ticket.** Test bills are real, read from the read-only replica (session in brackets):

**PART A: switch OFF, right after the deploy. At most 6 messages.**
| # | Page | Message | Expected bill |
|---|---|---|---|
| 1 | general (home or Explore) | `What is AB 12 in Nevada?` | NV 2027 (84th) AB 12: "Authorizes certain retirees from the Public Employees' Retirement System to return to work" |
| 2 | general | `Tell me about House Joint Resolution 14 in Virginia` | VA 2027 HJ 14: "Constitutional amendment; tax exemption for motor vehicles owned for personal, noncommercial use" (read as HJ, not HB 14). Note: the 2027 session has no HJ 1 (lowest is HJ 14); HJ 1 exists only in 2026 |
| 3 | general | `H. 3003 in South Carolina` | SC 2027-2028 H 3003: "Parental and Filial Consortium Claims" (bare `H` shape). Note: H 3001 is not stored for 2027-2028 (only in 2025-2026: "House Rules"); replica shows 677 SC bills in 2027-2028 |
| 4 | a bill page | `Summarize this bill` | unchanged behaviour: a summary of that page's own bill |
| 5 | general | `this is useless, let me talk to a person` | the normal human handoff, no internal line |
| 6 | spare | a retry of one above only if it failed | |

**PART B: later, only after the owner's separate go to turn the switch ON. At most 3 messages**, on a general page, where the model may call `get_bill`:
1. `What happened to AB 1 in Nevada?` expect NV 2027 AB 1: "Revises provisions relating to certain vehicles used by the Department of Corrections".
2. `Tell me about SB 1 in Nevada` expect NV 2027 SB 1: "Makes an appropriation to the Legislative Fund for the costs of the 84th Legislative Session".
3. `Tell me about House Joint Resolution 20 in Virginia` expect VA 2027 HJ 20: "Legacy property managed retreat studies; JLARC to study, non-federal sponsor contributions".

**STOP SIGNS (stop, report, and the way back is used if needed):** any `requires_human` or other internal line in a reply; a reply naming the wrong bill or state; an error or timeout; the first reply taking much longer than the earlier baseline (about 20 seconds); a tool-call fragment or JSON visible in a reply; any 5xx in the container log.

## Not authorized
* Any other change; the knowledge-base refresh or any embedding, ingestion or Pinecone write.
* **Turning the switch ON** (its own request later, on the owner's go).
* Any manifest, broker or ddp-sync change; emails; Voatz; Slack; the legacy 2.0 server.
* A second restart; a rebuild of other images.
* Any chat test without the owner's words. You do not chat.
* Acting on this note alone, or on any relayed go.

## Where the VOTEBOT-76 Montana host steps belong
Not here: they are ddp-sync and manifest steps (SYNC-267: ddp-sync #389 and ddp-open-states #764: a pull and restart of ddp-sync, then the manifest re-read), to come as their own request on the ddp-sync and ddp-open-states ops-handoff branches. VoteBot's deploy does not change the embedding host.

## Suggested words for the owner
> VoteBot's chat will read typed bill numbers better on general pages: "AB 12", "H. 3001" and "House Joint Resolution 1" will be read as the right kind of bill (today some are missed or read as the wrong bill). To ship it the chat service restarts once, which closes any chat that is open at that moment. A new "look up a bill" feature ships switched off and does nothing until you turn it on in a later, separate step. The way back is the previous version, ready on the machine. Nothing else is touched (website, broker, ddp-sync, knowledge base).

Options: **"Yes, deploy now (a chat may be open)"** / **"Yes, but wait until no chat in 10 minutes"** / **"Not yet"**.
What he gets: typed bill numbers like AB 12, H. 3001 and House Joint Resolution now read correctly on general pages; the get_bill tool is built but dormant.

## What I check afterwards
Your report against the read-backs above (health 200 printed, the 40-character commit read after the restart, 0 errors at 1 and 5 minutes, `False`, only VoteBot restarted, the chat count and the "no other job" gate), then Mac-side: the diff, the commit on main. The staging check only on the owner's words.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
