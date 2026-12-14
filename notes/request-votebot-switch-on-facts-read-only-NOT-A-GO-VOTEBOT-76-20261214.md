# Request (NOT A GO, READ-ONLY): VoteBot switch-on facts (VOTEBOT-76)

## Who answers what (please read first)

This note is read by the votebot-branch prod agent. Please answer what you can run yourself and say plainly which questions belong to another prod agent, so each gets its own note:

* the ddp-sync host: asks 2 and 3 (and the part of 2 about which index VoteBot's own server reads)
* the broker host / ddp-broker-py ops-handoff agent: asks 1 and 5
* the ddp-api host agent (the EC2 api-v3 host): ask 4

If you cannot run an ask, reply "not mine: for <agent>" and I will post that agent its own note.

## What I need from you

Nothing may be changed. Counts and setting NAMES only. No keys, no URLs with credentials, no hosts, addresses or private ids in the reply (this branch is public).

1. [broker host] The broker's list of states that have at least one tracked scorecard bill today: two-letter codes and the tracked-bill count per state. VoteBot builds its "states with voting now" sentence from the broker route `GET /api/jurisdictions/` (votebot `src/votebot/services/broker_lookup.py:362` `get_active_states`, the call is at line 378). Please give what that route returns today, plus the tracked-bill count per state.
2. [ddp-sync host] The NAMES (not values of any secret) of the settings `PINECONE_INDEX_NAME` and `KNOWLEDGE_BASE_INDEX_NAME` as set on the ddp-sync host, and the index name each resolves to. For reference, at origin/main: ddp-sync `src/ddp_sync/config.py:94` is `pinecone_index_name: str = "votebot-large"`, `config.py:101` is `knowledge_base_index_name: str = ""`, `infrastructure/docker-compose.prod.yml:164` sets `KNOWLEDGE_BASE_INDEX_NAME=ddp-knowledge-base`; votebot `src/votebot/config.py:14` is `CANONICAL_PINECONE_INDEX_NAME = "ddp-knowledge-base"` and `infrastructure/docker/prod.env.defaults:6` is `PINECONE_INDEX_NAME=ddp-knowledge-base`. Also: the index name VoteBot's own server is set to read (name only), and a yes/no on whether the `/sync/unified` route (`src/ddp_sync/api/routes/sync_unified.py`) is enabled and has been used.
3. [ddp-sync host agent, or whoever can read the vector index] Read-only index stats: per-state vector counts in the knowledge-base index (or "none") for TX, MO, VA, NV, WA, FL, CA, SC, AR, AZ, VT, MT, TN, IN. If a per-state count needs a metadata query that costs reads, "index stats only" is fine: give the totals per namespace.
4. [api-v3 host, the EC2 one; ddp-api host agent] Whether it holds each of those same 14 states' data: a count of bills per jurisdiction id that have a 2027 or 2026 session, from its own read-only API or a read-only SQL count.
5. [broker host] The output lines of `onboard_jurisdiction --iso2 XX --check` (read-only) for VT, TN, TX, IN: session rows present, session code, people count, and the Voatz organisation present (yes/no only; BROKER-233).

Expected reply format: a small table in a `reply-` note, one row per state, plus the index names.

## Not authorized

Any write, any embedding, any index change, any restart, any deploy, any scrape, any chat message, any other state, any refresh, anything beyond the five reads above. This is NOT a go for anything.

## What I check afterwards (Mac side)

I compare your counts with the Mac replica and the manifest, fill the readiness table in the VoteBot switch-on readiness one-pager, and suggest tickets for the gaps.

## What each answer unblocks

VoteBot's switch-on readiness for the first 2027 states (VT, MT, TN, TX, IN): which states VoteBot names, whether their bill text is searchable, and whether `/sync/unified` can write to the wrong index. No deadline: answer whenever you next read this branch.

Ticket: VOTEBOT-76 (Votebot Upgrades session).
