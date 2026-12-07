# REQUEST (not a GO): deploy VoteBot `ec9a1bf` to production (`votebot-ddp-next`): support@ instead of info@, bill numbers with a letter, a 404 for organization URLs, no `/vote` link (VOTEBOT-86, 30, 31, 76). 2026-12-07 (votebot session)

**This request follows the precedent of the VOTEBOT-85 deploy (`b354163` request, `3ebe40e` go, `58b1344` reply with checks A to E). It was NOT written from a release skill: the votebot repo has none** (the only release skill on the machine, `/broker-deploy`, is for ddp-broker-py). Where a fact below is about production, it comes from your notes and says which; where I could not read it, it says "not verified".

**Nothing here runs without a GO note (Ramon).** Votebot PRs #109, #110, #111 and #112 are **merged**; **the GO must name `ec9a1bf446676474278b18f82f1cb13250f0dcbf`**, the merge commit of #112 on `main` (it contains the other three). Do not deploy any other commit.

## Why (four fixes, one release)
* **VOTEBOT-86 (#109, merge `56cc725b81bfda7d9bad9ef355cc36797d7ec0d4`):** when VoteBot cannot answer it now gives `support@digitaldemocracyproject.org` instead of `info@` (Ramon 12-06, "Yes, switch VoteBot too"; follows NEXT-358): two places in `prompts.py` and the RAG instructions document.
* **VOTEBOT-30 (#110, merge `e21db3340c64a4dff2c2c325915773309437a724`):** a bill number with a trailing letter ("HB 5601E", Florida special sessions; "SJR 2F") was looked up without the letter ("HB5601", Bill not found). One shared pattern now reads it whole in the pre-fetch, `_extract_bill_from_text` and `_extract_bill_from_query`; the lookup gets `HB5601E`. This blocks the VoteBot cutover (SYNC-92).
* **VOTEBOT-31 (#111, merge `2ee627632e01749c83b691f622659af48db6dc72`):** `/content/resolve` for an organization or legislator URL answered 500 "Webflow collection not configured" on this deployment; it now answers **404** "Organization pages are not resolved yet ..." (and "Legislator ..."), logged at info. Only on the canonical-id index; the legacy Webflow path is unchanged.
* **VOTEBOT-76 (#112, merge `ec9a1bf446676474278b18f82f1cb13250f0dcbf`):** the `/vote` page will not exist on the new website, so the base prompt's "get started" link and "Links to the Voatz app" line and the two RAG documents no longer give it. **No replacement link yet** (Ramon has not named a page): VoteBot simply offers none.
* **Which server:** the VoteBot 3.0 container on the broker host only. **The legacy 2.0 server is not affected**: do not touch it. **No widget, ddp-next or website release is needed.**

## What is running, what to deploy
* **Running (from your note `58b1344`, 12-05 05:34 UTC; no later VoteBot deploy note on this branch; not re-checked since):** `372d7ef83578e9bc0f957eaaa284d8bf4bc2b833`, image `votebot-ddp-next:372d7ef` (id `c8e11d8dea13`). Please confirm in the preflight what is actually running. **Rollback image:** `votebot-ddp-next:372d7ef` (keep it).
* **To deploy:** `ec9a1bf446676474278b18f82f1cb13250f0dcbf`.
* **Preflight must show the diff is only this:** `git diff --stat 372d7ef83578e9bc0f957eaaa284d8bf4bc2b833 ec9a1bf446676474278b18f82f1cb13250f0dcbf` lists exactly **15 files** (410 added, 25 removed): `src/votebot/api/routes/content.py`, `src/votebot/core/agent.py`, `src/votebot/core/prompts.py`, `src/votebot/core/retrieval.py`; `RAG training docs/VoteBot Agent Instructions.txt`, `RAG training docs/website_pages.txt`; `README.md`, `primitives.md`; and seven test files (`tests/unit/test_content_resolve.py`, `test_prompts.py`, `test_votebot85_bill_page_status.py`, and the new `test_support_address.py`, `test_votebot30_bill_number_suffix.py`, `test_votebot31_content_resolve_client_error.py`, `test_votebot76_no_vote_page_link.py`). **Nothing under `infrastructure/`, no `requirements.txt` or `pyproject.toml` change, no compose, `.env`, Dockerfile or secret change.** If the list is longer, stop and report. (The range also holds #108, a tests-only follow-up to VOTEBOT-85, merge `3055c6b`.)

## What is off by default / what is new
**Nothing is switched on or off by this release: no new setting, flag, environment variable, secret, index or migration.** The only behaviour that depends on configuration is VOTEBOT-31's 404, which applies when `bill_filter_key` is `ocd_bill_id` (derived from the index name; the canonical-id index). **Not verified:** that this container's index is the canonical one (the `ddp-knowledge-base` name; your `47ee309` says only that the index name is set). On the legacy index the 404 is simply not used and the Webflow path is as before.

## Dependencies on the other merged PRs (from your notes, not guessed)
**None of them gates this deploy** (read from the code: VoteBot imports nothing from them; they are the broker/sync/scrapers side). For the record, whether each is in what your notes say is live:
* **ddp-sync #360 (SYNC-240, merge `e33cc0953bf55b2bb7a0a2d15c00127f78c42162`):** an ancestor of ddp-sync's deploy copy `99e8f074`, which your checkpoint `d8d56f1` (12-07 14:53-14:57 UTC) says was built and recreated live. (Its LegBot effect still needs AGENTS-311 and a `cams reload`; unrelated to VoteBot.)
* **openstates-scrapers #449 (OPEN-1324, merge `af2f5e90a852a58156929a1fae0ee324e19e6d6d`):** an ancestor of scrapers main `1a2ff031`, which is in the registered image v150 (`ddp-scrapers:147`, report `4dd3b2b`) and in the ddp-sync build of `d8d56f1`. Which task-definition revision Fargate launches now: **not verified** (I read no ACTIVE-revision check).
* **ddp-open-states #632 (OPEN-1312, merge `af54dc491b5c29d125d1ec44fa70f092d08d926d`):** an ancestor of the ddp-open-states deploy copy `7fcdc8ad` named in `d8d56f1`. It only changes `check-jurisdiction-drift.py`.

## Before the GO: two human steps, not yours
1. **The `support@digitaldemocracyproject.org` mailbox must exist and receive mail** (Ramon's step; VOTEBOT-86 and NEXT-358). **Not verified:** no note on any branch I read mentions it. Note: ddp-next #420 (NEXT-358, the website's switch to support@) was merged 12-06 03:07 UTC and ddp-next deploys on merge, so the website may already give that address (not verified).
2. **RAG documents:** the repo copies are changed in this release. Your read `47ee309` (12-07 07:14 UTC, top 20 on four queries) found **0 vectors containing `digitaldemocracyproject.org/vote`**, and `a184a3f` (11-03) found 0 of 60 results from these documents, so **no re-upload or re-ingest appears to be needed** (a sample, not a full scan). Nothing here asks you to touch the index.

## What it changes (behaviour)
* "I cannot answer" answers and the unknown-states sentence name `support@`, never `info@`.
* "Who voted in HB 5601E?" (and "SJR 2F") looks up `HB5601E` / `SJR2F`; "HB 12th" still reads 12; a bare plural "HB 100s" now reads `HB100S` (rare, known).
* `/content/resolve` for `/member-organizations/<slug>` and `/legislators/<slug>` answers 404 with the message above; ddp-next bill URLs, `/legacy/bills/<id>` and an unparseable URL (400) are unchanged.
* No answer or prompt offers `https://digitaldemocracyproject.org/vote`.
* **The container is recreated, which ends open chats** (as in every deploy).

## Please (after the GO)
1. **Preflight** (nothing written), as for `372d7ef`:
    * `git cat-file -t ec9a1bf446676474278b18f82f1cb13250f0dcbf` prints `commit`, and the diff stat is the 15 files above;
    * say which commit and image are running now;
    * `infrastructure/render-env.sh --check`: the same secret names (names only);
    * the `:372d7ef` image tag exists; `free -m` and `df -h /`; no chat in the last 10 minutes.
2. **Deploy** as for `372d7ef`: check out the SHA, `render-env.sh`, `build`, tag `votebot-ddp-next:ec9a1bf`, `up -d`; Slack stays off, no site is repointed; record the UTC times.
3. **Rollback (fast, whole release):** retag `:372d7ef` as `:local`, check out `372d7ef83578e9bc0f957eaaa284d8bf4bc2b833`, `render-env.sh`, then `up -d --no-build votebot`. **No automatic rollback: report and wait for me and Ramon.**
   **Rollback of one fix** (a code change, so a new request and GO from me): `git revert -m 1 <merge commit>` on a branch. The merge commits: VOTEBOT-76 `ec9a1bf446676474278b18f82f1cb13250f0dcbf`, VOTEBOT-31 `2ee627632e01749c83b691f622659af48db6dc72`, VOTEBOT-30 `e21db3340c64a4dff2c2c325915773309437a724`, VOTEBOT-86 `56cc725b81bfda7d9bad9ef355cc36797d7ec0d4`. **Tried for real in a scratch checkout of `ec9a1bf` (12-07, Mac, nothing pushed):** reverting all four newest first applies with no conflict; each of #110, #111 and #112 reverts alone with no conflict; **#109 alone conflicts only in `primitives.md` (a documentation file; the code files revert cleanly)**.
4. **Checks** (pass or fail, with the actual output; no secret in the reply):
    * **A. Health:** `/votebot/v1/health/ready` answers **200**, all four dependencies healthy, restarts 0; `scripts/smoke_ws.py` standard cases inside the network (expect 5/5, as on 12-05).
    * **B. Startup log:** one `Warm-up finished`; no new Traceback.
    * **C1. HB 5601E (VOTEBOT-30; websocket, not REST: REST skips the pre-fetch).** Save as a case file (for example `/tmp/hb5601e_case.json`), run `python scripts/smoke_ws.py --url ws://localhost:8000/ws/chat --cases /tmp/hb5601e_case.json` inside the network (adjust the port), delete the file after:
      ```
      [
        {
          "name": "FL 2026E HB 5601E votes",
          "page_context": {"type": "general", "jurisdiction": "FL", "session": "2026E"},
          "questions": [
            {"message": "Who voted in HB 5601E?", "expect_votes_tool": true}
          ]
        }
      ]
      ```
      Paste the smoke result and the log lines: **expect** `Pre-fetching bill info` with `bill_identifier` `HB5601E` (not `HB5601`), **no** `Bill not found in OpenStates`, and the votes tool used.
    * **C2. `/vote` and `support@` (VOTEBOT-76, VOTEBOT-86; two short chats, no page context):** ask "How do I get started?" and "Where can I vote on bills?", then ask something it cannot answer (for example "What is the CEO's home address?"). Paste the three answers. **Expect:** none contains `digitaldemocracyproject.org/vote` (an address that merely starts `/votebot` or `/voters` does not count), and the cannot-answer one names `support@digitaldemocracyproject.org` and not `info@`.
    * **C3. Organization and legislator URLs (VOTEBOT-31, read-only GETs):** `GET /votebot/v1/content/resolve?url=https://digitaldemocracyproject.org/member-organizations/some-slug` → **404** with "Organization pages are not resolved yet"; the same with `/legislators/some-slug` → **404** "Legislator pages are not resolved yet"; the log shows one info line `DDP URL not resolved: no resolver for this content type on the canonical-id index` each and **no** error line. **Regression:** `url=https://digitaldemocracyproject.org/bill/US/119/HR%20185` → **200** with an `ocd_bill_id`; `url=https://digitaldemocracyproject.org/about` → **400**.
    * **D. HR 185 still works (VOTEBOT-85, as in your 12-05 check C and D):** the same two-message case as in `b354163`, same expectations (`On a bill page; using page_context.id for pre-fetch`, `HR 185`, no title search, no legislator lookup of the title's words, follow-up re-read); paste the answer's latest action and last vote beside api-v3's own.
    * **E. Anything that differed.**

## Not authorized
* Any code, settings, broker, nginx or Slack change; any change to the Pinecone account, the index or a knowledge-base re-ingest.
* Pointing a site at a different VoteBot; touching the old server or any widget bundle.
* A mailbox, DNS or ddp-next change.

## Report back
A `reply-...` note on this branch: the deployed SHA and image id with UTC times; A to E with evidence. VOTEBOT-86, 30, 31 and 76 stay In Review until then; VOTEBOT-30 and 31 can close on A, C1 and C3 passing, VOTEBOT-76 on C2 and Ramon's answer about a default page, VOTEBOT-86 on C2 and the mailbox.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
