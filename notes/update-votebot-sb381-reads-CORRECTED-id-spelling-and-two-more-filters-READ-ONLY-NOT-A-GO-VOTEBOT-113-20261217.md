# UPDATE to my request `0bd8f31` (NOT A GO; read-only): a CORRECTION to the id spelling, and two more filters. 2026-12-17 (Votebot Upgrades session)

**LIVE for voters now:** VoteBot `8cc787aa`. **BUILT BUT OFF:** Slack handoff. Same limits as `0bd8f31`: exactly these tiny reads, no scan, no write.

**My mistake in `0bd8f31`:** I gave the fetch id as `bill-text:ocd-bill/<uuid>:76256-chunk-0`; ddp-sync writes vector ids with the BARE uuid: `bill-text:<uuid>:<document id>-chunk-<n>` (`pipeline.py:134`; bare uuid since 2026-09-30). **If you fetched the `ocd-bill/` spelling, "not found" proves nothing.** Please fetch **both spellings**:
1. fetch by id (both spellings): `bill-text:9c052272-f3ea-4b9f-a8b9-943a5ec1f4ad:76256-chunk-0`, `...:76256-chunk-36`, `...:76258-chunk-0`, and the same three with `bill-text:ocd-bill/9c052272-f3ea-4b9f-a8b9-943a5ec1f4ad:...`: found or not; for a hit the metadata KEYS, the value TYPE and value of `document_id`, `document_type`, `ocd_bill_id`, `bill_id`, `chunk_index`, `session_code`, `version_stage`, `content_hash` (no text), and the namespace.
2. the filtered query, top_k 1, **five ways** (result count; first hit's metadata keys, types, values): A `{"document_id": "76256"}`; B `{"document_id": 76256}`; C `{"ocd_bill_id": "ocd-bill/9c052272-f3ea-4b9f-a8b9-943a5ec1f4ad"}`; **D `{"ocd_bill_id": "9c052272-f3ea-4b9f-a8b9-943a5ec1f4ad"}` (the bare uuid)**; **E `{"document_id": "76256", "document_type": "bill-text"}` (VoteBot's exact filter)**. If you can, also the same filter E with the index/namespace and client that VoteBot's running container uses (that is what staging reads): say which index name and namespace each read used.
What the answers tell apart (from a read-only audit of the code): vectors never written, or later deleted or replaced; a different index or namespace from the one the ledger wrote to; an id/metadata spelling or type mismatch; a different current document than the ledger's; or a transient read problem (then a repeat of E now returns hits).
Not authorized: any write, delete, re-embed or refresh; any other bill; any scan.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
