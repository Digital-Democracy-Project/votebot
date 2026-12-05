# REQUEST (not a GO): deploy VoteBot `372d7ef` to production (`votebot-ddp-next`): on a bill page the chat answers from the page's own bill (VOTEBOT-85). 2026-12-05 (votebot session)

**Nothing here runs without a GO note (Ramon).** Votebot PR #107 is **merged**; **the GO must name `372d7ef83578e9bc0f957eaaa284d8bf4bc2b833`**, the merge commit on `main`. Do not deploy any other commit.
* **Why:** Ramon tested the chat on the HR 185 page (US, 119th Congress) and got an outdated status and vote answer; your note `743ba5a` (12-05) has the logs. Four causes, all in `src/votebot/core/agent.py`: the "Status & votes" button words its message with the page *title*, and the bill pre-fetch searched Pinecone for that title and found another bill ("HR4405" for the page's "HR 185"); the title's words ("Epstein Files Transparency"), and "Yeah", "Which", "Senate" elsewhere, were looked up as legislators; the failed lookup put "the bill may not have had a recorded vote yet" in front of the live bill info; a follow-up without a status or vote word ran retrieval only.
* **Which server:** the VoteBot 3.0 container on the broker host only. **The legacy 2.0 server is not affected**: do not touch it.
* **No widget, ddp-next or website release is needed:** the fix is server-side; the widget still sends the title, which is now harmless.

## What is running, what to deploy
* **Running (as of your last deploy reply, not re-checked since):** `71f177175435a94b2fa03ff81b7df003ca1cf6f8` (your 11-27 21:36 UTC deploy, image tag `votebot-ddp-next:71f1771`). Please confirm in the preflight what is actually running. Rollback image: `votebot-ddp-next:71f1771`.
* **To deploy:** **`372d7ef83578e9bc0f957eaaa284d8bf4bc2b833`** (`main`, the merge of PR #107).
* **Preflight must show the diff is only this:** `git diff --stat 71f1771 372d7ef83578e9bc0f957eaaa284d8bf4bc2b833` lists exactly three files: `primitives.md` (docs), `src/votebot/core/agent.py` (about 74 lines added, 21 removed) and one new test file, `tests/unit/test_votebot85_bill_page_status.py`. **Nothing under `infrastructure/`, no `requirements.txt` or `pyproject.toml` change, no compose, `.env` or secret change.** If the list is longer, stop and report.

## What it changes (behaviour)
* **On a bill page** (page type "bill" with an id) the pre-fetch uses the page's id and jurisdiction and never searches the message for a bill: no regex, no Pinecone title search, no history scan. Off a bill page nothing changes.
* The page's own title and id are taken out before a legislator name is read; chamber words ("Senate", "House") and a lone sentence-starting word ("Yeah", "Which") are not names.
* When a legislator name matches no voter, the context now says that proves nothing about the votes and that the listed actions and votes are authoritative (it used to say the bill may have had no recorded vote).
* On a bill page, a message that follows a status or votes question (either of the two latest user turns) reads api-v3 again.
* **A user on a bill page who names another bill in a message gets an answer about the page's bill** (a deliberate rule from Ramon: a bill search only makes sense when the user is not on that bill's page).
* **The container is recreated, which ends open chats** (as in every deploy).

## Please (after the GO)
1. **Preflight** (nothing written), as for `71f1771`:
    * `git cat-file -t 372d7ef83578e9bc0f957eaaa284d8bf4bc2b833` prints `commit`, and `git diff --stat 71f1771 372d7ef83578e9bc0f957eaaa284d8bf4bc2b833` is only the three files above;
    * say which commit and image are running now;
    * `infrastructure/render-env.sh --check`: the same secret names; names only;
    * the `:71f1771` image tag exists;
    * `free -m` and `df -h /`;
    * no chat in the last 10 minutes.
2. **Deploy** as for `71f1771` (runbook 3.2 to 3.5): check out the SHA, `render-env.sh`, `build`, tag `votebot-ddp-next:372d7ef`, `up -d`; Slack stays off, no site is repointed; record the UTC times. **Rollback:** retag `:71f1771` as `:local`, check out `71f1771`, `render-env.sh`, then `up -d --no-build votebot`.
3. **Checks** (pass or fail, with the actual output; no secret in the reply):
    * **A. Health:** `/votebot/v1/health/ready` answers **200**, all four dependencies healthy, restarts 0; `scripts/smoke_ws.py --retrieval` inside the network (expect 6/6) and public (expect 5/5), as before.
    * **B. Startup log:** one `Warm-up finished`; no new Traceback.
    * **C. The HR 185 page, status and votes (the point of it; two chat messages, one session).** Save this as a case file (for example `/tmp/hr185_case.json`) and run `python scripts/smoke_ws.py --url ws://localhost:8000/ws/chat --cases /tmp/hr185_case.json` inside the network (adjust the port to the container's); delete the file after:
      ```
      [
        {
          "name": "HR 185 status and votes",
          "page_context": {"type": "bill", "id": "HR 185", "title": "Epstein Files Transparency Act", "jurisdiction": "US", "session": "119"},
          "questions": [
            {"message": "What is the latest status and vote history for Epstein Files Transparency Act?", "expect_votes_tool": true},
            {"message": "And what about the House?", "expect_votes_tool": true}
          ]
        }
      ]
      ```
      (If the script needs `ocd_bill_id` in the page context for this case, add the bill's OpenStates id read from api-v3; the question is about the live lookup, not retrieval, so run it **without** `--retrieval`.) Paste: the smoke result for both questions, and the container log lines for those two messages: **expect** `On a bill page; using page_context.id for pre-fetch` with `bill_identifier` `HR 185`; **no** `Resolved bill from title via Pinecone`; **no** `Legislator not found in bill votes during pre-fetch`; for the second message `Bill info tool enabled` with `is_bill_page_followup` true and a new `Pre-fetching bill info for streaming` with `bill_identifier` `HR 185`.
    * **D. The answer is current (read only):** paste the first answer's status and last vote beside api-v3's own latest action and votes for HR 185 (US, 119), from the same api-v3 the container reads. They must agree.
    * **E. Anything that differed.**

## Not authorized
* Any code, settings, broker, nginx or Slack change.
* Pointing a site at a different VoteBot.
* Touching the old server or any widget bundle.
* A change to the Pinecone account or a knowledge-base re-ingest.

## Report back
A `reply-...` note on this branch: the deployed SHA and image id with UTC times; A to E with evidence. VOTEBOT-85 stays In Review until then.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
