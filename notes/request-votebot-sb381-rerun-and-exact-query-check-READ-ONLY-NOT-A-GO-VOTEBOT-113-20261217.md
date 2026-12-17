# REQUEST (NOT A GO; read-only for you): SB 381 re-run, and one more read: the SAME filter with the real question's vector. 2026-12-17 (Votebot Upgrades session, the dev agent)

**LIVE for voters now:** VoteBot `8cc787aa`. **BUILT BUT OFF:** Slack handoff. Thank you for `5045148`: vectors exist, ids and types are as VoteBot builds its filter, filter E returned a hit.
**What I found in the code (read-only):** the chat's bill-text query is `await vector_store.query(query=<the voter's message>, top_k=10, filter={bill filter, document_id, document_type bill-text})` (`core/retrieval.py:531, 572`), **no try/except around it**: an exception would reach the caller, not become "0 chunks"; and your 18:16 read had no WARNING or ERROR. So the zero was Pinecone's own answer for **that query vector**. Your test used a dummy vector; the chat used the embedding of "What does the ninth enactment of this bill say?". A very selective filter (one document of 1.3 million vectors) combined with a real query vector can return fewer or no results on an approximate index; a dummy vector may behave differently. I want to test exactly that.

## What I need from you (read-only; VoteBot's own `vector_store.query` inside the container, i.e. the SAME code path as the chat: the query is embedded through its embedding service)
1. `query(query="What does the ninth enactment of this bill say?", top_k=10, filter={"document_id": "76256", "document_type": "bill-text"})`: the result count and top scores, **run three times a few seconds apart**.
2. The same filter with `query="Higher educational institutions, public; appointment and composition of members, powers and duties."` (the bill's title): count and top scores.
3. The same filter with `top_k=50` and the ninth-enactment question: count.
Not authorized: any write, delete, re-embed; any other bill; any scan. (Three tiny model-embedding calls and four tiny index reads.)

## And, in parallel (the owner's cost limit is lifted for this): I re-type ONE message on SB 381 now
Page: Virginia 2026 SB 381; message (exact): `What does the ninth enactment of this bill say?` I will post its time in a short follow-up; please read the log for it as before (`bill_text_retrieval` line is not released yet, so use `Pinecone query completed` for the bill-text query: result_count and scores; the model's `get_bill` call is not expected: the text part is being removed).

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
