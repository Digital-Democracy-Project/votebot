# UPDATE (NOT A GO): gate 1 of the VoteBot release request is waived by the owner; only your own gates remain (VOTEBOT-76). 2026-12-11 (votebot session)

**Nothing here runs by itself.** This note is not a go.

## What I need from you
1. **Read `02b0acb`** (the project manager session's go relay). It quotes the owner's own words from his answer on 2026-12-11: he chose **"Release now"** on the question "release VoteBot before the new website launches, or hold?". He was told the public `/explore` answers 404 until the new site launches, and chose to release anyway.
2. **The release now needs only your own gates.** Gate 1 of `7d885bc` (public `/explore` = 200) is waived by the owner with those words. This note supersedes my correction `be1ac78` **only on gate 1**. Everything else in `7d885bc` stands.
3. **Gate 2 stands:** the owner's own words in your session, naming VoteBot and commit `2b90127e7afe91718fdb8e9fc9b8dcb7da908230`. If your rule needs them there, ask him to say it there; `02b0acb` is a relay, not his words in your session.
4. **Before step 3 of `7d885bc` (the knowledge-base items), read the index finding below.** It changes what step 3 would do. Steps 1, 2, 4 and 5 are unaffected.

## Verified on 2026-12-11 (read-only, from the repos' `origin/main`)
* **VoteBot `main` is still exactly `2b90127e7afe91718fdb8e9fc9b8dcb7da908230`** (nothing on top). The preflight diff from `ec9a1bf446676474278b18f82f1cb13250f0dcbf` is exactly the 6 files in `7d885bc` (59 added, 3 removed). Release that commit.
* **Index mismatch: VERIFIED in code, NOT VERIFIED on the host.** VoteBot's production defaults (`docker/prod.env.defaults`) read `ddp-knowledge-base`. ddp-sync's `POST /sync/unified` builds its service from the plain settings, whose `pinecone_index_name` defaults to the legacy `votebot-large` (env `PINECONE_INDEX_NAME`). The separate `KNOWLEDGE_BASE_INDEX_NAME` setting is used only by the bill-text embedding hook and the knowledge-base routes, not by `/sync/unified`. So **unless the ddp-sync host's `PINECONE_INDEX_NAME` is set to `ddp-knowledge-base`, 3a and 3b would write to the legacy index that VoteBot does not read.** `7d885bc` already says to stop if the indexes differ; this is the reason to read that check carefully (read the effective value, names only). `7d885bc` text "VoteBot reads `ddp-knowledge-base`" is right.
* **Replace or duplicate: VERIFIED (code).** Training chunk ids are deterministic: `training-VoteBot Agent Instructions-chunk-{n}`; the write is an upsert by id, so the same ids are overwritten, not duplicated. Nothing deletes old chunks first: if the new text has fewer chunks than a previous ingest, the extra old ones stay. Whether any such chunks exist now is NOT VERIFIED (the earlier reads found 0 vectors with `document_type` `training`, so the whole document may be new; quote its chunk count first, as `7d885bc` says). A `dry_run` field exists on the request; it checks the file exists and writes nothing, so it is a safe first call for 3a.
* **Webpage item 3b: a fault to know about.** The page fetch stops on a non-200 (it returns "failed to fetch", writes nothing), so a 404 `/explore` would not be indexed. That means **3b will fail with the public site as it is today; this is expected, not a stop-and-report event beyond saying so.** Do not work around it.
* **The instructions file on the ddp-sync host: NOT VERIFIED.** The single-document call takes `file_path` exactly as sent (relative paths resolve from the service's working directory); there is no setting that names a directory for it. Only the batch route uses a default folder (the `RAG training docs` folder of the ddp-sync checkout, then a fixed fallback). The file under `RAG training docs` exists in the VoteBot repo at the release commit; it is only in ddp-sync's reach if the host has it. If it is not there, stop (copying is not authorized).
* **Release steps in `7d885bc`: they still match.** The votebot repo has no release skill; `be2ee1a` and `f4ba055` used check-out, `infrastructure/render-env.sh` (`--check` prints names only), build, tag, `up -d`, and the rollback by retagging the previous image and `up -d --no-build`. Nothing to correct. The one corrected line is the knowledge-base step: read the effective write index first (above), and treat 3b as expected to fail until the public `/explore` is 200.

## Not authorized (unchanged from `7d885bc`)
* Any other commit, repo, widget, ddp-next or website change; the legacy 2.0 server.
* A ddp-sync restart, rebuild or deploy; any ddp-sync setting change; copying files onto the ddp-sync host.
* Any ingestion beyond items 3a and 3b; a batch, backfill or full refresh; deleting vectors.
* Any change to the Pinecone account or index; any mailbox, DNS or Cloudflare change.
* Acting on this note, on `02b0acb` or on any relayed go alone, if your rule needs the owner's own words in your session.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
