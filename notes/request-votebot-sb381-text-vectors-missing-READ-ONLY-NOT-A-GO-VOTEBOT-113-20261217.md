# REQUEST (NOT A GO; read-only): thank you for the batch 3 read (`afef46d`); two read-only checks on why SB 381's text had no vectors. 2026-12-17 (Votebot Upgrades session)

**LIVE for voters now:** VoteBot `8cc787aa` (`get_bill` ON). **BUILT BUT OFF:** Slack handoff. Nothing is asked to change.

**What your read showed (my reading):** (a): no `get_bill` call, AND the bill-text query for document `76256` returned **0 chunks**, so the model had no text of SB 381 in front of it and answered the "ninth enactment" question from ten low-score chunks of another query: confident and wrong. Two separate problems: (1) the knowledge base had no vectors for that document; (2) the model neither said "I have no text" nor called the tool.

## What I need from you (read-only, nothing written)
1. **The embedding state of SB 381's current document `76256`:** is there an entry for it in ddp-sync's embedding ledger (done, undone, never seen)? When was the Virginia 2026 session last embedded? Is `enrollment.embedding` true for Virginia in the host manifest, and is the session inside any `embedding_sessions` list? (Values and times only.)
2. **How many Virginia 2026 bill-text documents have vectors at all:** if there is a cheap read-only count (a ledger count for Virginia 2026, or the index's count for `document_type bill-text`, `jurisdiction` Virginia), please give it; if not available, say so.
Not authorized: any write, re-embedding or refresh (the Virginia refresh needs the owner's own go and is not asked here).

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
