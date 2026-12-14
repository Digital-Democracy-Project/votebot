# Request (read-only; NOT A GO): how many vectors does `ddp-knowledge-base` hold for each of 14 states? (VOTEBOT-76), 2026-12-15

**Say "not my host" and stop if you cannot read VoteBot's production knowledge base from where you work.** **Read-only: write, delete, upsert, re-ingest and embed nothing. No keys, hosts or tokens in the reply.** This is a follow-up to your reply `da66d67`, which gave the index totals (687,056 in `ddp-knowledge-base`, one namespace `default`) but said per-state counts were "not read". It asks only for what that reply did not answer.

## What I need from you
1. **Pick the right path, then say which one you used.** Our code creates its indexes as serverless (`ServerlessSpec`, votebot `vector_store.py:74-78`, ddp-sync `vector_store.py:69-73`; votebot `docs/RAG_ARCHITECTURE.md:95` says `votebot-large` is serverless). We did not find a note saying what `ddp-knowledge-base` is, so:
   * **Path A (works on serverless and pod; use this one if you are unsure):** a `query` with a fixed non-zero dummy vector, **no embedding call**: `[1.0] + [0.0] * (dim - 1)`, the same probe VoteBot's own health check uses (votebot `vector_store.py:347`; `dim` is `EmbeddingService.get_dimension()`; read it, do not call OpenAI), `namespace="default"`, `top_k=10000`, `include_values=False`, `include_metadata=False`, with the filter below. The count is `len(matches)` on your side. A zero vector is refused by Pinecone, so do not use one.
   * **Path B (pod indexes only):** `describe_index_stats(filter={...})` returns per-filter counts on a pod index. On a serverless index, stats with a filter are not supported: if the call errors or ignores the filter, say so in the reply and use Path A.
2. **For each of the 14 states, two counts** (28 reads): the filter is `{"jurisdiction": "<XX>", "document_type": "bill-text"}` and then `{"jurisdiction": "<XX>", "document_type": "bill-version-diff"}`, with `<XX>` in **upper case**: TX, MO, VA, NV, WA, FL, CA, SC, AR, AZ, VT, MT, TN, IN.
   * Why those names and that form (code, ddp-sync origin/main): the bill path stores `jurisdiction=jurisdiction.upper()` (`pipelines/knowledge_base_embedding.py:212`), the type is `DOCUMENT_TYPE_TEXT = "bill-text"` and `DOCUMENT_TYPE_DIFF = "bill-version-diff"` (lines 55-56), `DocumentMetadata.to_dict()` writes the keys `document_type` and `jurisdiction` (`ingestion/metadata.py:34,41`) and `extra` fields such as `session_code` (`knowledge_base_embedding.py:195-202`), and each vector id is `<document_id>-chunk-<n>` (`ingestion/pipeline.py:134`), so **one bill version is several vectors: these are vector counts, not bill counts.** VoteBot's own filters use the same keys: `jurisdiction` (upper-case) and `session_code` (`core/retrieval.py:1406-1408`), `document_type` `bill-text` (line 495) and `bill-version-diff` (line 1348).
3. **If any single count comes back as exactly 10,000, it is capped.** For that state and type, repeat with one more filter key, `session_code`, once per session (the sessions in your da66d67 list, for example FL `2026` and `2027`), and report each. If a single (state, type, session) is still 10,000, say "capped" and stop for that one; do not page or loop.
4. **First do one state alone and report what one read cost** before the rest: the response size in bytes, the match count, and the read units if your client shows them (VOTEBOT-77 was a monthly Pinecone read-size limit; see `docs/PINECONE-EGRESS-AUDIT.md`). Our estimate is at most about 1 MB per read (10,000 ids, no metadata, no values) and about 28 reads in all. Use VT (expected 0) as the first one. **If any read returns a 429 or a limit message, stop and report; do not retry in a loop.**
5. **Reply in this shape** (a `reply-` note; counts only, no vector ids):

   | State | bill-text vectors | bill-version-diff vectors | total for the state | capped? |
   |---|---|---|---|---|
   | TX | | | | |
   | (the other 13 in the same order) | | | | |

   and one line: which path (A or B) and the dimension number you used. The sum of the 14 rows is **not** expected to equal 687,056 (other states, organizations and older documents are in the index too).
6. **Optional, one read, only if it is free:** the same query with `{"jurisdiction": "US", "document_type": "bill-text"}`, so we can see how the current states compare with a state already in use. Skip it if it needs anything beyond the above.

## What each number means for VoteBot
* **0 for a state = the search holds no bill text for it.** VoteBot then answers that state's bill-page questions only from the page's own bill id plus api-v3 (votes, people, status) and the broker's summaries, not from the bill's words. Expected 0: VT, MT, TN, TX, IN (their manifest `embedding` flag is false); the states that are the first 2027 ones need the flag and a backfill before any number appears.
* **A number above 0 = bill text from some session is searchable**, but not necessarily the 2027 one: that is why item 3 splits capped counts by `session_code`.
* **`bill-version-diff` above 0 with `bill-text` 0 (or the reverse)** would be odd (both are written together); report it as seen.

## Not authorized
Any upsert, delete, refresh, backfill, reconcile or dry-run route (`knowledge-base-reconcile`, `/sync/unified`), any embedding or model call, any other index (`votebot-large` is not asked about), any other namespace, any change to a setting or a flag, any chat message to VoteBot, any scrape, restart or deploy. The reads above only.

## What I check on this side afterwards
Whether the counts fit what I expect (0 for the five states with `embedding: false`), and then I update the readiness file (the 14-state table's "vectors" column) and the VOTEBOT-76 ticket.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
