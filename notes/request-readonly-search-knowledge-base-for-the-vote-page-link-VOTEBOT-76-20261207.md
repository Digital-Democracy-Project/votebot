# Request (read-only; NOT A GO): does production's knowledge base hold the `/vote` page link or the two RAG documents that give it? (VOTEBOT-76), 2026-12-07

**Say "not my host" and stop if you cannot read VoteBot's production knowledge base (the Pinecone index `ddp-knowledge-base`) from where you work.** **Read-only: change, delete and re-ingest nothing.** No keys in the reply.

## What I need from you
1. **Search the index read-only** with VoteBot's own retrieval code or client (inside the VoteBot container if that is where its settings live; never print a key or a token): for each text below take the top 20 matches:
   - `Be friendly and engaging with the user and offer them important links: https://digitaldemocracyproject.org/vote`
   - `Links to the Voatz app are available here: https://digitaldemocracyproject.org/vote`
   - `Core Pages (High Priority) https://digitaldemocracyproject.org/about https://digitaldemocracyproject.org/faq https://digitaldemocracyproject.org/vote https://digitaldemocracyproject.org/tally`
   - `offer the link to get started https://digitaldemocracyproject.org/vote`
2. **Report, per hit whose text contains `digitaldemocracyproject.org/vote`** (not `/votebot`, not `/voters...`): the score, the vector id, the metadata field NAMES and their values for source type, source name or file, URL, and any ingested-at or updated date (not the whole chunk text). Also: how many such vectors in all, and whether any vector's source says `training`, `training_docs`, `VoteBot Agent Instructions` or `website_pages`.
3. **Reply** with the time (UTC), the host and the client you used, and the values above. If a query fails or you cannot tell hits from other text, say so and stop.

## Why
VOTEBOT-76: the page `https://digitaldemocracyproject.org/vote` will not exist on the new website (Ramon, 2026-11-17), yet VoteBot's prompt and two documents in the repo's `RAG training docs/` folder (`VoteBot Agent Instructions.txt`, `website_pages.txt`) offered it as a link. The change in the repo (votebot PR for VOTEBOT-76, not merged) removes those lines. If the knowledge base already holds those documents, or the `/vote` page itself, VoteBot can still retrieve and repeat the link after a deploy, and the ticket requires the knowledge-base copy to be refreshed too. On 2026-11-03 your search for a different typed list in these documents found 0 of 60 results (VOTEBOT-74, reply `a184a3f`), so this is a re-check for this URL.

## Not authorized (do not do)
Any write, delete, re-ingest or refresh, even if you find stale chunks: that is a separate request that needs Ramon's go (it would also need his answer on which page, if any, replaces `/vote`). Any deploy, restart or rebuild.

## What I check afterwards
I put your counts on VOTEBOT-76 and say in the PR whether a refresh is needed. If nothing is found, the repo change alone satisfies the knowledge-base line.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
