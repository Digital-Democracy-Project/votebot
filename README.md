# VoteBot 2.0

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An open-source, high-performance, context-aware chat API for the Digital Democracy Project.

## Overview

VoteBot 2.0 is a RAG-powered chatbot API that provides intelligent, context-aware responses about legislation, legislators, and civic engagement. It's designed to be UI-agnostic and can be integrated with various chat interfaces.

## Features

- **Context-Aware Responses**: Understands the page context (bill, legislator, organization, general) to provide relevant answers
- **RAG-Powered**: Uses Pinecone vector database for semantic search and retrieval
- **Multi-Phase Retrieval**: For bill queries, prioritizes legislative text over CMS summaries, with dedicated phases for organization positions, vote records, and version changelogs. Phase 5 fires on "what changed / what was added / difference" queries and surfaces `bill-changelog` documents (LLM-generated diffs produced by DDP-Sync on each version transition)
- **Organization-Aware Retrieval**: Scoped retrieval on org pages via `webflow_id`/`slug` filters on the legacy index, or `broker_org_id` on the canonical-id index (mirrors bill/legislator pattern), plus query-based detection for org queries on non-org pages. Fetches all related chunks for complete bill position data
- **Legislator Slug Resolution (legacy index only)**: Automatically resolves legislator slugs from Webflow pages to OpenStates person IDs via Webflow CMS lookup, enabling correct Pinecone filtering even when only the URL slug is available
- **Webflow CMS Runtime Lookup (legacy index only)**: Webflow is deprecated. VoteBot 3.0 (the canonical-id index, ddp-next) never consults it, and the legacy mode is removed by VOTEBOT-17. Bidirectional Webflow CMS pre-fetch — fetches authoritative org positions for bill→org queries (99.1%) and bill positions for org→bill queries (100%), bypassing Pinecone similarity thresholds
- **Legislators live from api-v3 (canonical-id index)**: legislators are not embedded, so a legislator page, or a message about a legislator, is answered from api-v3's `/people` (party, chamber, district, contact, links). A legislator page should pass the OpenStates person id as `id` (`ocd-person/<uuid>`); without one, its `title` (the name) and `jurisdiction` are used. On a bill page a name is looked up only when it is probably a person's (two capitalised words such as "Ashley Moody", or any name after a cue like "senator"; acronyms, state names, titles and question words are ignored, so "Summarize this bill" makes no call); on other pages the message must also say "senator", "representative", "legislator" and the like. All the live lookups for one message (legislators and the broker) share one 8-second budget. Several matches are listed so the bot asks which one (with the total when api-v3 has more than it returned); if api-v3 is slow or failing the model is told the records could not be retrieved and must not state a legislator's role or contact details from memory. Votes still come from the live bill lookup.
- **Positions from the broker (canonical-id index)**: organization positions on a bill, a bill-page organization's bills, and organization details on a dispute come from ddp-broker-py's public reads (`/api/bill-organization-positions/current/`, `/api/organizations/{id}/positions/`, `/api/organizations/{id}/`), not Webflow. Needs `DDP_BROKER_API_ROOT`; a broker problem costs the enrichment, never the answer
- **Webflow CMS Verification on Disputes (legacy index only)**: On the canonical-id index a dispute verifies only organizations, from the broker. When users challenge information, fetches authoritative details from Webflow CMS for the current page entity (bill facts, legislator party/chamber/district, org type/website) and injects as high-priority context
- **DDP data on bill and legislator pages (canonical-id index)**: a bill page is answered with ddp-broker-py's LegBot analysis, its concept poll and DDP's constituent-alignment scorecard; a legislator page, with the scorecard when the page carries the person id. See [Broker data on bill and legislator pages](#broker-data-on-bill-and-legislator-pages-canonical-id-index)
- **Bill Info Tool**: Real-time OpenStates lookups for full bill details (status, sponsors, votes) on bills not in the RAG system
  - Automatic jurisdiction detection from message text ("Virginia HB 2724" → VA)
  - Session year fallback (tries current year, then previous 2 years)
  - Party affiliation enrichment for vote records
- **Web Search Fallback**: Automatically searches the web (via OpenAI web search + Tavily) when RAG confidence is low
- **User Analytics & Behavioral Logging**: Event-based logging system with three event types (`message_received`, `query_processed`, `conversation_ended`), three-level identity model (visitor, session, conversation), two-level intent classification, grounding status tracking, fallback detection, and conversation boundary analysis. All events logged to date-partitioned JSONL files for offline evaluation and analytics.
- **Quick-Action Buttons**: Three preset buttons on bill pages — "Summary", "Pros & cons", "Status & votes" (visible labels; full descriptions on `aria-label` for screen readers). Buttons stay visible across the chat session and are disabled in-flight to prevent double-fires. Summary + pros/cons responses are cached in Redis (slug-keyed with amendment-triggered invalidation via pub/sub from DDP-Sync on the legacy index; on the canonical-id index keyed by `ocd_bill_id` and stamped with the current version, so a new version is a miss without any event; 7-day safety TTL). Status/votes button is never cached — always hits live OpenStates. Gated on `VOTEBOT_QUICK_ACTION_BUTTONS` (default `false`); enabled in production 2026-04-29. See [plans/PLAN-quick-action-buttons.md](plans/PLAN-quick-action-buttons.md).
- **Opinion Elicitation (exploratory)**: A guided opinion-capture feature — multi-position opinion vectors, Polis-based clustering, Memberstack accounts, Catalist voter verification — has been discussed as a future direction. Not implemented in VoteBot; design docs now live in the ddp-infra repo.
- **Human Handoff**: Supports seamless handoff to human agents when needed via Slack
- **Multi-Source Data**: RAG index is built from Congress.gov, OpenStates, Webflow CMS, and custom sources — ingestion itself is handled by [DDP-Sync](https://github.com/Digital-Democracy-Project/ddp-sync), a standalone service
- **Data Sync**: Content ingestion (bills, legislators, orgs), sync handlers, CLI tooling, and scheduled jobs all live in [DDP-Sync](https://github.com/Digital-Democracy-Project/ddp-sync) — VoteBot itself is chat/RAG-only and contains no ingestion code
- **High Performance**: Designed for 1000+ concurrent conversations. Retrieval queries and the pre-model lookups run concurrently, and each message's per-phase timings are logged; see [Latency](#latency)

## Tech Stack

- **Framework**: FastAPI (Python 3.11+)
- **Vector Database**: Pinecone
- **LLM**: OpenAI GPT-4.1 (via Responses API with web search)
- **Embeddings**: OpenAI text-embedding-3-large
- **Caching / Cross-Worker State**: Redis (thread-to-session mapping, pub/sub for multi-worker handoff, active jurisdictions tracking, bill version cache, quick-action button cache)
- **Database**: PostgreSQL — config field (`DATABASE_URL`) is reserved but not currently used by any application code; no Postgres driver is in `pyproject.toml`

## Quick Start

### Prerequisites

- Python 3.11+
- Docker and Docker Compose (optional)
- API keys for OpenAI, Pinecone, Congress.gov, and OpenStates

### Installation

1. Clone the repository:
```bash
cd votebot
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -e ".[dev]"
```

4. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys
```

5. Run the development server:
```bash
python -m votebot.main
```

Or using Docker:
```bash
docker-compose -f infrastructure/docker/docker-compose.yml up
```

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key | Yes |
| `PINECONE_API_KEY` | Pinecone API key | Yes |
| `PINECONE_ENVIRONMENT` | Pinecone environment (default: us-east-1) | Yes |
| `PINECONE_INDEX_NAME` | Pinecone index name (default: `votebot-large`). **Also decides how bills are filtered in retrieval:** `votebot-large` is keyed by `webflow_id`; exactly `ddp-knowledge-base` (the name in `CANONICAL_PINECONE_INDEX_NAME`, overridable with `CANONICAL_PINECONE_INDEX_NAME`) is keyed by `ocd_bill_id`. The value is stripped and lowercased, and empty means unset. Any other name keeps `webflow_id` retrieval and logs a startup warning. The startup log shows the index and the chosen key. Switching the index, or rolling back, is this one setting. | Yes |
| `PINECONE_NAMESPACE` | Pinecone namespace (default: default) | No |
| `API_KEY` | API key for authentication | Yes |
| `WEBFLOW_VOTEBOT_API_KEY` | Webflow CMS API key (read-only, used at query time by `/content/resolve` and runtime CMS lookups) | Legacy index only (VoteBot 3.0 never reads it) |
| `WEBFLOW_SCHEDULER_API_KEY` | Webflow CMS API key with CMS:write scope (not currently read by any VoteBot code path — used by DDP-Sync for gov-url updates) | No |
| `WEBFLOW_BILLS_COLLECTION_ID` | Webflow bills collection (used by `/content/resolve` and runtime CMS lookups) | Legacy index only (VoteBot 3.0 never reads it) |
| `WEBFLOW_LEGISLATORS_COLLECTION_ID` | Webflow legislators collection (used by `/content/resolve` and runtime CMS lookups) | Legacy index only (VoteBot 3.0 never reads it) |
| `WEBFLOW_ORGANIZATIONS_COLLECTION_ID` | Webflow organizations collection (used by `/content/resolve` and runtime CMS lookups) | Legacy index only (VoteBot 3.0 never reads it) |
| `VOTEBOT_DETERMINISTIC_CITATIONS` | When the model writes no `[Source: ...]`, cite the page's own retrieved chunks (those carrying the bill's / organization's id) that the answer shares distinctive words with (VOTEBOT-21; `core/citations.py`). A general page, a greeting, a refusal or an answer that says it does not know gets none. `false` returns only the citations the model wrote | No (default `true`) |
| `DDP_SITE_BASE_URL` | Base URL of our own site (ddp-next), e.g. `https://digitaldemocracyproject.org`. On the canonical-id index, bill sources and citations link to `{base}/bill/{JURISDICTION}/{SESSION}/{IDENTIFIER}` instead of the legislature's URL (that page links to the legislature). No default host: unset leaves links unchanged | No |
| `DDP_BROKER_API_ROOT` | Base URL of ddp-broker-py. `/content/resolve` uses its public bill endpoints to turn a ddp-next bill URL into an OpenStates bill id, and the chat reads organization positions, LegBot analysis, concept polls and scorecards from it. No code default (production's `prod.env.defaults` sets the broker's private door, `http://nginx:8081`, INFRA-29); unset means ddp-next URLs return 503 (Webflow URLs are unaffected) and no broker data reaches an answer | For ddp-next bill URLs |
| `CONGRESS_API_KEY` | Congress.gov API key | For federal bills |
| `DDP_OPENSTATES_API_ROOT` | Base URL of DDP's OpenStates replica: ddp-api's proxy, or api-v3 itself. **Required**: VoteBot reads OpenStates only from the replica, never from the public API; a root on `openstates.org` (or a subdomain) is refused, and the app refuses to start without this and the credential below. No hardcoded fallback. `/health/ready` reports the replica as `ddp_openstates_replica` | Yes |
| `DDP_OPENSTATES_AUTH_HEADER` | How the credential below is sent: `bearer` (default, for ddp-api's proxy) or `x-api-key` (api-v3 itself accepts only `X-API-Key` and answers 403 to a Bearer token). Exactly one shape is ever sent | No |
| `DDP_OPENSTATES_BEARER_TOKEN` | The credential for the replica: a ddp-api key for its proxy (`Authorization: Bearer ...`) or api-v3's key (`X-API-Key`), per the setting above. The two shapes must never both be sent on the same request. Missing or empty: the app does not start | Yes |
| `TAVILY_API_KEY` | Tavily API key for web search fallback | For web search |
| `REDIS_URL` | Redis connection URL (cross-worker handoff state) | For multi-worker |
| `SLACK_BOT_TOKEN` | Slack Bot Token (xoxb-...) | For handoff |
| `SLACK_APP_TOKEN` | Slack App Token (xapp-...) | For handoff |
| `SLACK_SUPPORT_CHANNEL` | Slack channel for support | For handoff |
| `HANDOFF_UNANSWERED_TIMEOUT_SECONDS` | Seconds before an unanswered handoff ends (default 300) | No |
| `QUERY_LOG_ENABLED` | Enable production query logging (default: true) | No |
| `QUERY_LOG_DIR` | Directory for JSONL query logs (default: logs/queries) | No |
| `SCHEDULER_ENABLED` | *Deprecated* — sync scheduling has moved to [DDP-Sync](https://github.com/Digital-Democracy-Project/ddp-sync) | No |
| `SIMILARITY_THRESHOLD` | RAG similarity threshold (default: 0.1) | No |
| `VOTEBOT_QUICK_ACTION_BUTTONS` | Enable quick-action buttons on bill pages + Redis response cache (default: false) | No |

## API Endpoints

### Chat

```
POST /votebot/v1/chat
```

Process a chat message and return a response.

**Request Body:**
```json
{
  "message": "What does this bill do?",
  "session_id": "abc123",
  "human_active": false,
  "page_context": {
    "type": "bill",
    "id": "HR-1234",
    "jurisdiction": "US",
    "session": "119"
  }
}
```

> **Note**: `page_context.session` should contain the OpenStates-friendly session identifier (e.g., "119" for 119th Congress, "2025" for state legislative sessions). This is used for vote verification lookups. Webflow CMS calls the equivalent field `session-code`; the WebSocket protocol (used by the chat widget) accepts either `session` or `session-code` in the raw payload, but the REST `PageContext` schema only recognizes `session`.

**Response:**
```json
{
  "response": "This bill establishes...",
  "citations": [
    {
      "source": "Congress.gov",
      "document_id": "bill-HR-1234",
      "excerpt": "..."
    }
  ],
  "confidence": 0.85,
  "requires_human": false,
  "web_search_used": false,
  "bill_votes_tool_used": false
}
```

### Health Checks

```
GET /votebot/v1/health       # Basic health check
GET /votebot/v1/health/ready # Readiness check (verifies dependencies)
GET /votebot/v1/health/live  # Liveness check
```

`/health/ready` reports `pinecone`, `openai`, `ddp_openstates_replica` (the replica's `/healthz`) and `redis` (`unavailable`, not a failure, when Redis is not reachable). The OpenAI check is a real completion so that readiness means chat can be served, but it makes **at most one model call a minute** (a healthy result is kept 60 s, a failure 10 s), however often the endpoint is polled. **The Pinecone check is one real query too** (VOTEBOT-78: one match, no metadata, no values, a few dozen bytes back, from a fixed unit vector so OpenAI is not called), kept the same way, so a refused read (the 2026-11-26 monthly read limit) shows as `pinecone: unhealthy` instead of "Online" with every message failing; it costs **at most one Pinecone read a minute per process while healthy (1,440 a day), and one every 10 seconds while failing (at most 8,640 a day)** however often the endpoint is polled, times the number of processes (a refused read returns no data). **Known limit:** the Pinecone client has no query timeout set here (the old check had none either), so a hung Pinecone makes the readiness call wait instead of answering `degraded`; a poller's own timeout is what reports it.

### WebSocket

```
WS /ws/chat?session_id={session_id}
```

Real-time streaming chat with human handoff support.

The page context in the payload may carry `ocd_bill_id` (a ddp-next bill page) and, on a legislator page, `id` as `ocd-person/<uuid>`. **`ocd_bill_id` is the bare OpenStates UUID only**: a prefixed (`ocd-bill/...`) or malformed value is dropped, not repaired, and the bill is then not pinned. A new page-context key must be added to `_page_context_from_payload` in `api/routes/websocket.py`, or it is silently dropped.

### Content Resolution

```
GET /votebot/v1/content/resolve?url={ddp_url}
```

Resolve a DDP URL to content metadata for the chat widget.

Two kinds of bill URL are understood:

- **ddp-next** (`/bill/{jurisdiction}/{session}/{gov_id}[/slug]` — the new site's bill page, gov_id URL-encoded, e.g. `HB%20219`, with an optional slug of any length — or `/legacy/bills/{broker_id}` (also `/legacy/bills/{broker_id}-{slug}`); the older `/explore/{jurisdiction}/{session}/{gov_id}`, `/bills/{broker_id}` and `/bills/{jurisdiction}/{session}/{gov_id}` still resolve, because the site redirects them (307, NEXT-69) but a server does not follow a redirect, and links with them are already out there): resolved through ddp-broker-py (`DDP_BROKER_API_ROOT`) to the bill's OpenStates id. ddp-broker-py has no bill-detail endpoint, so this uses its public `/api/bills/{id}/scorecard/` (broker id to jurisdiction, session and gov_id) and `/api/bills/resolve/` (those three to the bare OpenStates UUID). The result is the page context the widget sends back with each message; retrieval filters on its `ocd_bill_id` when the index is the canonical-id one (see `PINECONE_INDEX_NAME`). Errors: 404 unknown bill (the broker said so), 502 broker problem, a non-JSON or non-object broker body, or a broker answer without a valid bare UUID, 503 `DDP_BROKER_API_ROOT` unset. A bill that exists in OpenStates but has no row in the broker is a 404 here, since `/api/bills/resolve/` only knows the broker's bills.

ddp-next **legislator** (`/legislators/{id}[/name]`) and **organization** URLs are not resolved yet. On the new deployment (canonical-id index, no Webflow) `/content/resolve` answers them with a clear 404 ("Organization pages are not resolved yet ...", VOTEBOT-31) instead of a 500; on the legacy index they still take the Webflow path. `/content/resolve` has no code for a legislator URL: it does not call the broker for one. The broker's `/api/legislators/{id}/scorecard/` response does carry the legislator's OpenStates id (`legislator.openstatesId`; checked on the dev broker 2026-10-27), so the id can now be had, but ddp-next does not send it as the page's `id` yet (NEXT-77); until it does, a legislator page is answered by name lookup, without the scorecard. ddp-next has no organization page. **Fixed (VOTEBOT-31):** on the new deployment there is no Webflow collection (`WEBFLOW_*` unset by design), so such a URL used to end in a 500 ("Webflow collection not configured for organization"); it is now the clear 404 above. The widget builds an organization page context by hand (`{"type": "organization", "id": "<broker pk>"}`), which works.
- **Webflow** (`/bills/{slug}`): looked up in the Webflow CMS as before, returning `webflow_id`. Webflow is deprecated and VoteBot 3.0 never consults it. This path is kept only for a rollback to `votebot-large`, and is removed with the legacy mode by VOTEBOT-17.

**Example (Webflow):**
```bash
curl "https://api.digitaldemocracyproject.org/votebot/v1/content/resolve?url=https://digitaldemocracyproject.org/bills/one-big-beautiful-bill-act-hr1-2025"
```

**Response:**
```json
{
  "type": "bill",
  "id": "HR 1",
  "title": "One Big Beautiful Bill Act (HR1)",
  "jurisdiction": "US",
  "session": "119",
  "description": "The One Big Beautiful Bill Act aims to reform...",
  "status": "",
  "url": "https://digitaldemocracyproject.org/bills/one-big-beautiful-bill-act-hr1-2025",
  "slug": "one-big-beautiful-bill-act-hr1-2025",
  "webflow_id": "6512abc123..."
}
```

**Example (ddp-next) and response:**
```bash
curl "https://api.digitaldemocracyproject.org/votebot/v1/content/resolve?url=https://digitaldemocracyproject.org/bill/FL/2026/HB%20123"
```
```json
{
  "type": "bill",
  "id": "HB 123",
  "ocd_bill_id": "a3f7c0d1-1111-4222-8333-444455556666",
  "gov_id": "HB 123",
  "jurisdiction": "FL",
  "session": "2026",
  "url": "https://digitaldemocracyproject.org/bill/FL/2026/HB%20123",
  "ddp_url": "https://digitaldemocracyproject.org/bill/FL/2026/HB%20123"
}
```
`title` is included when the URL used a broker id (the scorecard carries it). `source_url` is not returned: neither broker endpoint has it, and the citation URL comes from the vectors' own metadata.

### Feature Flags

```
GET /votebot/v1/features
```

Returns the set of feature flags relevant to the chat widget. Public (unauthenticated) — only exposes booleans, no secrets. Used by the embeddable widget to discover whether to render quick-action buttons on bill pages.

**Response:**
```json
{
  "quick_action_buttons_enabled": false
}
```

### Button Cache Admin

```
DELETE /votebot/v1/cache/button/{slug}
```

Force-clear all cached button responses (`summary`, `pros_cons`) for a bill slug. Authenticated via Bearer token. Idempotent — returns the count of cache entries deleted (0–2). Useful when a manual content edit bypasses DDP-Sync's amendment detection. Normal cache invalidation is automatic via Redis pub/sub on bill version changes.

**Response:**
```json
{
  "slug": "hr-1234-2025",
  "deleted": 2
}
```

### Unified Sync API

> **Sync/ingestion has moved entirely to [DDP-Sync](https://github.com/Digital-Democracy-Project/ddp-sync).** VoteBot no longer implements a sync API, ingestion pipeline, or scheduler — it is a chat/RAG-only service (see `src/votebot/main.py`). DDP-API proxies `/sync/*` and `/trigger/*` to DDP-Sync, which runs as a standalone service on port 8001. See the DDP-Sync repo for its current sync API, request/response shapes, and CLI.

## Chat Widget

An embeddable JavaScript widget is available in the `chat-widget/` directory. See [chat-widget/README.md](chat-widget/README.md) for embedding instructions.

### Features

- **Context-Aware**: Automatically detects page context from DDP URLs or manual configuration
- **Cross-Page Session Persistence**: Chat session, conversation history, and popup state persist across full-page navigations via `sessionStorage` (scoped to browser tab, 30-minute timeout)
- **Smart Context Handling**: When the user navigates to a different entity, a fresh session starts with a new welcome message to avoid confusing the LLM with stale context
- **Streaming Responses**: Real-time token streaming with partial auto-scroll
- **Partial Auto-Scroll**: Force-scrolls to show typing indicator and start of response, then stops — user scrolls down at their own pace; "scroll to bottom" button appears when content is below
- **Auto-Open Modes**:
  - **Explicit mode** (`?ddp_url=...`): Widget auto-opens when URL parameter is provided
  - **Discovery mode**: Widget stays closed, auto-detects page context when opened
- **Bill Info Pre-fetching**: Fetches bill details from OpenStates before streaming for bills not in RAG

### Hosted Version

VoteBot is hosted at **https://votebot.digitaldemocracyproject.org/**

You can pass a DDP URL to provide page context:
```
https://votebot.digitaldemocracyproject.org/?ddp_url=https://digitaldemocracyproject.org/bills/one-big-beautiful-bill-act-hr1-2025
```

For running VoteBot for the new site (the old Webflow copy frozen on its own branch, the new copy on the new-infrastructure server, nginx, origins, bot monitoring, cutover and rollback), see [docs/RUNBOOK-civic-host-ddp-next.md](docs/RUNBOOK-civic-host-ddp-next.md).

### Embedding on Your Site

```html
<script>
    window.DDPChatConfig = {
        wsUrl: 'wss://api.digitaldemocracyproject.org/ws/chat',
        pageContext: {
            type: 'bill',
            id: 'HR 1',
            title: 'My Bill',
            jurisdiction: 'US',
            'session-code': '119'  // OpenStates-friendly session from Webflow
        },
        autoOpen: false,  // Set to true to auto-open on page load
        autoDetect: true  // Auto-detect DDP page context
    };
</script>
<script src="https://api.digitaldemocracyproject.org/widget/ddp-chat.min.js" async></script>
```

## Slack Human Handoff

VoteBot supports seamless handoff to human agents via Slack when users request human assistance.

### Setup

1. **Create a Slack App** in your workspace at https://api.slack.com/apps

2. **Enable Socket Mode** in the app settings

3. **Add Bot Token Scopes:**
   - `channels:history` - Read public channel messages
   - `channels:read` - List public channels
   - `chat:write` - Send messages
   - `groups:read` - List private channels
   - `groups:history` - Read private channel messages
   - `reactions:read` - Read message reactions
   - `users:read` - Get user info

4. **Add App Token Scope:**
   - `connections:write` - Connect via Socket Mode

5. **Subscribe to Bot Events:**
   - `message.channels` - Messages in public channels
   - `message.groups` - Messages in private channels
   - `reaction_added` - Emoji reactions

6. **Install the app** to your workspace

7. **Create a support channel** (e.g., `#votebot-support`) and invite the bot

8. **Add environment variables:**
   ```bash
   SLACK_BOT_TOKEN=xoxb-your-bot-token
   SLACK_APP_TOKEN=xapp-your-app-token
   SLACK_SUPPORT_CHANNEL=#votebot-support
   ```

### How It Works

1. User sends message like "I want to talk to a human"
2. VoteBot detects handoff request (`requires_human: true`). With no Slack tokens set the flag is always false, so the widget never offers the "talk to a human" button and the visitor just gets the normal answer
3. A thread is created in the support channel with conversation context
4. Thread-to-session mapping is stored in both local memory and Redis (`votebot:threads` hash)
5. Human agents reply in the Slack thread
6. Agent messages are published via Redis pub/sub (`votebot:agent_events` channel) for cross-worker delivery
7. The worker that owns the user's WebSocket receives the event and delivers it
8. Agent reacts with ✅ to resolve and return to VoteBot
9. If no agent replies within `HANDOFF_UNANSWERED_TIMEOUT_SECONDS` (default 300, five minutes), the handoff ends by itself: the visitor sees "Nobody from our team is available right now. You're chatting with VoteBot again." plus the support email, the input is freed, VoteBot answers again, and the Slack thread gets one line saying the handoff was closed. This is the same at any hour (there is no hours rule). A visitor who comes back on another worker after the time has passed gets the same ending on their next message

**Multi-worker support**: the number of uvicorn workers is `WEB_CONCURRENCY` (1 in production today; see [the runbook](docs/RUNBOOK-civic-host-ddp-next.md#38-how-many-workers)). Redis ensures that Slack events received by one worker are delivered to the user's WebSocket on another worker, and a chat session (history, handoff state) is kept in Redis too, so a visitor who reconnects to another worker keeps both. See [Troubleshooting](docs/TROUBLESHOOTING.md#human-handoff-messages-dropped-in-multi-worker-deployment) for details.

### Thread Format

```
🆘 Human Assistance Requested
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Session: abc12345
Page: Bill - Education Funding Act (FL-HB-1234)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Latest Message:
> I want to talk to someone about this bill

Recent Conversation:
👤 User: What does this bill do?
🤖 Bot: This bill addresses education funding...
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 Reply in thread to respond | ✅ to resolve
```

## Bill Info Tool

VoteBot includes a real-time bill information lookup tool that enables fetching full bill details (status, sponsors, actions, votes) for bills not in the RAG system. This uses OpenAI's function calling with the Responses API, and also works with streaming responses through pre-fetching.

### How It Works

1. **Hybrid Lookup Strategy**: Bills in the system are retrieved via RAG; bills NOT in the system are fetched live from OpenStates
2. **Automatic Bill Detection**: When a user mentions a bill identifier (e.g., "Virginia HB 2724"), the tool is automatically triggered
3. **Jurisdiction Extraction**: State names in the message are automatically mapped to state codes (e.g., "Virginia" → "VA")
4. **Session Year Fallback**: If a bill isn't found in the current year, the tool automatically tries previous years (2026 → 2025 → 2024)
5. **Party Affiliation Lookup**: Vote records are enriched with legislator party information from the OpenStates people endpoint
6. **Streaming Support**: For streaming responses (chat widget), bill info is pre-fetched before the stream starts

### Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `BILL_VOTES_TOOL_ENABLED` | Enable the bill info tool | `true` |
| `BILL_VOTES_RAG_CONFIDENCE_THRESHOLD` | RAG confidence below which tool is enabled | `0.4` |
| `WEBFLOW_ORG_LOOKUP_ENABLED` | Enable the runtime organization-position lookups (Webflow CMS on the legacy index, ddp-broker-py on the canonical-id index): the switch to turn them off without redeploying | `true` |
| `PDF_MAX_PAGES` | Maximum PDF pages to process per bill (0 = unlimited) | `1000` |

### Function Schema

```json
{
  "name": "get_bill_info",
  "description": "Get full bill information including status, sponsors, actions, and votes from OpenStates",
  "parameters": {
    "jurisdiction": "Two-letter state code (e.g., 'va', 'fl') or 'us' for federal",
    "session": "Legislative session (e.g., '2025', '2024')",
    "bill_identifier": "Bill identifier (e.g., 'HB 2724', 'SB 648')"
  }
}
```

### Example Usage

**Example 1: Bill not in Pinecone**

When a user asks "Tell me about Virginia HB 2724", VoteBot:
1. Extracts jurisdiction "VA" from "Virginia" in the message
2. Detects bill identifier "HB 2724"
3. Fetches from OpenStates: tries 2026, then 2025 (where the bill is found)
4. Returns full bill info including title, sponsors, status, actions, and votes

**Example 2: Vote breakdown by party**

When a user asks "How did Democrats vote on this bill?", VoteBot:
1. Uses the bill info already fetched (or fetches it)
2. Returns party breakdown: "Democratic: 35 Yes, 2 No" with individual legislator names
3. Party info is looked up from OpenStates people endpoint and cached per jurisdiction

### Data Returned

The bill info tool returns:
- **Bill metadata**: Title, description, session, jurisdiction
- **Sponsors**: Primary sponsor and co-sponsors
- **Status**: Latest action description
- **Actions**: Recent legislative actions with dates
- **Votes**: All recorded votes with:
  - Vote totals (Yes/No/Other)
  - Party breakdown (Democratic/Republican counts)
  - Individual legislator names grouped by party and vote

## Broker data on bill and legislator pages (canonical-id index)

On the canonical-id index, a bill or legislator page is answered with data from ddp-broker-py (`DDP_BROKER_API_ROOT`) appended after the retrieved sources. Details and the code names are in [primitives.md](primitives.md); in short:

| Page | Data | When it is fetched | Keyed by |
|------|------|--------------------|----------|
| Bill | LegBot analysis (summary, pros and cons, impact) of the current version | Every message on a bill page that names the bill | jurisdiction + session + identifier |
| Bill | Concept poll with tallies | Only when the message asks about polls, surveys or what people think | jurisdiction + session + identifier |
| Bill | DDP constituent-alignment scorecard (`GET /api/bills/{uuid}/scorecard/`) | Only when the message asks about alignment (see below) | `page_context.ocd_bill_id`, bare UUID |
| Legislator | The same scorecard (`GET /api/legislators/{uuid}/scorecard/`) | Only when the message asks about alignment, a score, or voting with their district | `page_context.id` = `ocd-person/<uuid>` |

- **The alignment question gate** (`asks_about_alignment`): "accountability", "aligned/alignment", "scorecard" and "in line with" count on their own; "constituents", "district" or "voters" count only next to a word about voting or wanting, so "which districts does this bill affect?" is not a scorecard question. On a legislator page "score" and "vote with" also count; "what district do they represent?" is a profile question.
- **No id, no call.** The scorecard routes take only the bare, hyphenated UUID, so a bill page without a usable `ocd_bill_id`, or a legislator page whose `id` is not `ocd-person/<uuid>`, makes no scorecard request. A legislator page without the id is answered as before, by name through api-v3.
- **Size cap.** Scorecards are large (76 KB for a bill's two motions, 400 KB for a long-serving legislator), so only counts and a short list are kept: for a bill, the first 5 legislators who went against their district in each of the first 4 motions; for a legislator, the counts, the alignment score and the 5 most recent votes against their district and 3 with it (about 1.5 KB each).
- **What wins over the scorecard.** The scorecard lists only one motion per chamber, and a district's choice is the majority of its constituents on DDP. For what happened in a vote, the live vote record wins; for a legislator's current role, the api-v3 profile wins. The formatted block says so.
- **Provenance and failure.** The analysis is labelled AI, staff or partly each, per part. Each broker lookup has its own time budget inside the message's shared 8-second one, so a slow or failing one costs only its own context, never the answer.

## Legislator Voting Records

VoteBot maintains a reverse index of legislator voting records, enabling queries like "How did Ashley Moody vote on HR 1?" to find answers directly in the legislator's voting record document.

### Architecture

1. **Bill-Votes Documents**: When bills are synced with `include_openstates=True`, vote records are extracted and stored with inline OpenStates person IDs in the format `[ocd-person/uuid]Name (Party-State)`

2. **Federal Legislator Cache**: A local cache of US Congress members' OpenStates person IDs, used to match federal legislators (who don't have person IDs in vote records) to their stable IDs

3. **Legislator-Votes Documents**: A reverse index built from bill-votes documents, creating per-legislator voting record documents keyed by OpenStates person ID

4. **Name Enrichment**: During legislator-votes document creation, last-name-only entries (e.g., "Moody") are enriched with full names (e.g., "Ashley Moody") from the federal legislator cache. This improves search ranking for full-name queries.

5. **Vote Verification**: When users challenge or dispute vote information, VoteBot automatically fetches directly from OpenStates API to verify. This works from **any page type** (bill, legislator, organization, or no page context). Triggered by phrases like "are you sure", "double check", "that's wrong", or "verify". The verification:
   - Works from any page type — extracts bill identifier from message text or conversation history when not on a bill page
   - Gets session via: `/content/resolve` → extracts `session-code` from Webflow → widget passes to WebSocket
   - Falls back to calculating Congress number from year if session not provided
   - Searches for legislator by **last name** (e.g., "moody" matches "Moody (R-FL)")
   - Prioritizes **final passage votes** over procedural votes (motion to commit, cloture, etc.)
   - Returns authoritative data that overrides RAG results

6. **Webflow CMS Verification on Disputes**: When users challenge information, VoteBot also fetches authoritative details from Webflow CMS for the current page entity:
   - **Bill pages**: name, identifier, status, description, jurisdiction
   - **Legislator pages**: name, party, chamber, district, DDP score
   - **Organization pages**: name, type, website, description
   - Injected as highest-priority context before all other sources

### CLI Commands

```bash
# Refresh the federal legislator cache (538 members of Congress)
python -m votebot.utils.federal_legislator_cache

# Show cached legislators
python -m votebot.utils.federal_legislator_cache --show
```

> **Note**: Bill syncing (which injects OpenStates person IDs into vote content) and building the `legislator-votes` reverse index from `bill-votes` documents are now handled by [DDP-Sync](https://github.com/Digital-Democracy-Project/ddp-sync) — this functionality no longer lives in VoteBot. `federal_legislator_cache` is the one piece VoteBot still owns locally, since the chat agent depends on it at query time (`src/votebot/core/retrieval.py`).

### Document Types

| Document Type | Description | ID Format |
|--------------|-------------|-----------|
| `bill` | CMS summary (description, support/oppose, org positions) | `bill-webflow-{webflow_id}` |
| `bill-text` | Current legislative text (PDF/HTML) — overwritten on each version | `bill-pdf-{webflow_id}` |
| `bill-text-history` | Permanent per-version copy of bill text — never overwritten | `bill-text-history-{webflow_id}-{version_date}` |
| `bill-changelog` | LLM-generated diff between consecutive versions (gpt-4o-mini). Legacy index only | `bill-changelog-{webflow_id}-{version_date}` |
| `bill-version-diff` | **Not embedded** on the canonical-id index (decided 2026-10-05). "What changed" is answered from api-v3's stored diff, read live; see "What changed" below | none (read live) |
| `bill-votes` | Per-bill vote records with all legislators | `bill-votes-{webflow_id}` |
| `legislator-votes` | Per-legislator voting history | `legislator-votes-{person_uuid}` |

#### Version-aware answers (canonical-id index only)

On the `ddp-knowledge-base` index every version of a bill is embedded, so retrieval has to say which one it is reading:

- **Current by default.** For a bill page VoteBot asks api-v3 (`/bills/ocd-bill/{uuid}?include=versions`, cached 120 s; a failed lookup is remembered 45 s and the call times out after 3 s) which version is current and filters `bill-text` to that version's `document_id`. "Current" is looked up per request, never stored on vectors. It is the latest classifiable version (stage not `unknown`); if that version has no archived text yet there is no current version, rather than an older one being called current.
- **Named versions.** A question naming a stage ("as introduced", "the engrossed version", "the text as enrolled", "as enacted"; bare "engrossed"/"enrolled"/"chaptered" count only with "version", "text", "draft" or "as", since "is it enrolled yet?" is a status question) or a date together with the word "version" or "draft" ("the version from March 4, 2026") is answered from those versions instead; stages are api-v3's `introduced / amendment / chamber_passage / final_passage / enacted`.
- **What changed.** Diffs are not in the index: a changelog question reads api-v3's stored `diff_from_previous_version` live (the current version's, or the named version's), labelled with both versions and cut to 12,000 characters per version with a note when cut. Every classifiable version has a stored diff (api-v3, since OPEN-118) except a bill's first version and any whose predecessor has no saved text, and for those the answer says it cannot show the change. Diffs together are capped at 12,000 characters, and what is omitted is said. If api-v3 cannot be reached the model is told so and must say it could not retrieve the change, rather than describe it from memory; a version with no stored diff is told apart from an outage. A diff is only used when the version before it (api-v3's own lineage: classifiable versions in order) has archived text, so it is never labelled with the wrong comparison. Needs the replica (`DDP_OPENSTATES_API_ROOT`).
- **Display.** Chunks are grouped by version under a header like `HB 1 · Engrossed · 2026-03-04 · current`, and the prompt requires every claim to name its version.
- **Needs DDP's api-v3 (the replica).** The version fields exist only there. If api-v3 cannot be reached, no version filter is applied: the bill's chunks come back from every version, each labelled with its own, and the context says no version is current so the answer must not pick one silently. A version that is asked for (or the current one) but has no text in the index returns nothing rather than other versions.

### OpenStates Person ID Coverage

- **State bills**: ~100% coverage (person IDs from OpenStates API)
- **Federal bills**: ~68% coverage (matched via federal legislator cache)

## Data Ingestion

All content ingestion now happens in [DDP-Sync](https://github.com/Digital-Democracy-Project/ddp-sync), a standalone service — VoteBot contains no sync/ingestion code (removed in favor of DDP-Sync; see `src/votebot/main.py`). VoteBot only reads from Pinecone at query time, plus the runtime CMS/OpenStates lookups described below. The primary data sources (ingested by DDP-Sync) are:
- **Webflow CMS** - Bills, legislators, and organizations managed in Webflow
- **OpenStates** - Legislative history, votes, actions, and sponsored bills
- **Congress.gov** - Federal bill text and amendments
- **PDFs** - Bill text from legislative websites and Google Drive
- **DDP Website** - Static pages (about, FAQ, etc.) scraped for RAG
- **Training Docs** - Local text files for agent behavior customization

### Data Linkages

VoteBot maintains bidirectional linkages between content types:

| Relationship | Direction | Content | Runtime Lookup |
|--------------|-----------|---------|----------------|
| Bill ↔ Organization | Bill → Org | "Organizations Supporting/Opposing This Bill" | Webflow CMS (99.1%) |
| Bill ↔ Organization | Org → Bill | "Bills Supported/Opposed" with DDP links | Webflow CMS (100%) |
| Bill → Legislator | Vote Records | `[ocd-person/uuid]Name (Party-State)` format | OpenStates API |
| Legislator → Bill | Voting Record | `legislator-votes-{person_uuid}` documents | — |
| Legislator Page → ID | Slug → OpenStates ID | Resolves slug to `legislator_id` for Pinecone filtering | Webflow CMS |
| Dispute Verification | Any → CMS | Bill/legislator/org details on disputes | Webflow CMS |
| Vote Verification | Any → OpenStates | Legislator vote lookup (any page type) | OpenStates API |

> **Note**: The Pinecone rebuild/sync scripts formerly documented here (`scripts/rebuild_pinecone.py`, `scripts/sync.py`, `scripts/seed_data.py`, etc.) depended on the sync/ingestion code that has since moved to DDP-Sync, and were deleted from this repo (VOTEBOT-3). See [DDP-Sync](https://github.com/Digital-Democracy-Project/ddp-sync) for current ingestion, full-rebuild, and CLI tooling.

### Sync Scheduling

> **Sync scheduling has moved to [DDP-Sync](https://github.com/Digital-Democracy-Project/ddp-sync).** DDP-Sync runs as a standalone service on port 8001, handling all scheduled and on-demand sync operations. VoteBot no longer runs a scheduler — it is a chat-only service.

**Schedule (managed by DDP-Sync):**

| Content | Frequency | Time (UTC) |
|---------|-----------|------------|
| Bill versions | Daily | 04:00 |
| Legislators | Weekly | 06:00 Sunday |
| Organizations | Monthly | 08:00 1st |
| Voatz → Brevo user sync | Every 30 min | — |
| Webflow CMS batch jobs | Weekly | 03:00 Monday |

See [DDP-Sync README](https://github.com/Digital-Democracy-Project/ddp-sync) for full schedule, trigger endpoints, and configuration.

## Development

### Local dev copy on the Mac Studio

A copy of VoteBot runs on the Mac Studio against the **dev** stack, so a change can be tested without a production deploy: VoteBot on `127.0.0.1:8010`, the dev broker (`ddpbroker-web-1`, `:8080`), the local api-v3 (`:8002`), its own Redis (`votebot-dev-redis`, `127.0.0.1:6380`) and the shared Pinecone index `ddp-knowledge-base`, read-only. Ports are in the [ddp-infra port registry](https://github.com/Digital-Democracy-Project/ddp-infra#port-registry).

- **Config:** a git-ignored `.env` (mode 600). The OpenAI and Pinecone keys are the dev broker's (`ddp-broker-py/.env`) and the api-v3 key is `LOCAL_OPENSTATES_API_KEY` in `ddp-sync/.env`; set `DDP_BROKER_API_ROOT=http://localhost:8080`, `DDP_OPENSTATES_API_ROOT=http://localhost:8002`, `DDP_OPENSTATES_AUTH_HEADER=x-api-key`, `REDIS_URL=redis://localhost:6380/0`, `DDP_SITE_BASE_URL=http://localhost:3000`. **No Slack tokens**: one Slack connection per app token, and production holds it. Tests cost real (small) OpenAI usage.
- **Start:** `infrastructure/start-votebot-dev.sh` (creates the Redis container if missing, waits for Docker, the broker and api-v3, then runs `uvicorn`). As a system LaunchDaemon (`com.ddp.votebot-dev`, like ddp-sync and the others) it starts at boot; the plist is `infrastructure/launchd/com.ddp.votebot-dev.plist` and an admin installs it with `sudo bash infrastructure/install-votebot-dev-daemon.sh` (`--check` first, no sudo, changes nothing; `--uninstall` removes it); the service account has no sudo. It is installed (VOTEBOT-32, 2026-10-09): launchd restarts a killed process within seconds. The Mac Studio is a server and is rarely rebooted, so a reboot has not been tried; if the daemon does not return after one, `logs/dev-server.log` names what the start script was waiting for. Without the daemon, run the start script by hand.
- **Check:** `curl localhost:8010/votebot/v1/health/ready`, then `python scripts/smoke_ws.py --url ws://localhost:8010/ws/chat --cases scripts/smoke_cases.json --retrieval`.
- **Use FL 2026E HB 5601E** (it has real organization positions); FL HB 7089 is not in the dev broker. Known open bug (VOTEBOT-30): naming that bill by number in a message ("Who voted in HB 5601E?") looks up `HB5601`, without the trailing letter, so the live vote lookup fails; ask without the number on the bill's page. The REST endpoint skips the bill pre-fetch the chat widget uses, so test the streaming path over the websocket.

#### Reaching the dev VoteBot from the dev site (VOTEBOT-61)

`https://dev.digitaldemocracyproject.org` can talk to this copy instead of the production VoteBot 3.0 behind `mapapp.digitaldemocracyproject.org` (the broker host's `votebot-ddp-next` container, where the dev site's chat goes today), so the dev site runs this dev stack's code and data. Neither production VoteBot is touched by it: the 3.0 container stays as it is, and VoteBot 2.0 (`votebot.` and `api.digitaldemocracyproject.org`, the old server) is a different service that is not involved. The path, in order:

1. the widget connects to `wss://dev.digitaldemocracyproject.org/ws/chat` and calls `/votebot/v1/...` on the same host (the widget derives its HTTP base from the `wsUrl` it is given, so one setting moves both): ddp-next's `VOTEBOT_WS_URL` in its production checkout's `.env.local`;
2. the dev domain's nginx on EC2 (`deployment/nginx/dev.digitaldemocracyproject.org` in ddp-next, installed by hand) has two locations, `= /ws/chat` and `^~ /votebot/`, that proxy over WireGuard to `https://<the Mac Studio's private WireGuard address: in the production agent's notes>:443`;
3. the Mac's broker nginx container proxies those two locations to `VOTEBOT_UPSTREAM`, which is `http://host.docker.internal:8010` in the broker's `.env` on this machine (Docker's DNS resolves it to the host, so VoteBot keeps listening on `127.0.0.1` only; the default, `http://votebot-ddp-next:8000`, is the civic host's container, so no deployed host changes) (ddp-broker-py `infra/compose`, `.env.example`);
4. the dev VoteBot (`127.0.0.1:8010`, above).

This VoteBot's own `.env` needs `DDP_SITE_BASE_URL=https://dev.digitaldemocracyproject.org` (answer links point at the dev domain) and that origin in `ALLOWED_ORIGINS` (the widget calls the same host, so the browser sees no cross-origin request; it is there for any caller that is not same-origin). The websocket itself has no origin check. **A second site that calls VoteBot from the browser must be listed too**: the stage site is (VOTEBOT-83), because its chat reaches VoteBot cross-origin; without its origin the `features` and `content/resolve` calls are answered with no `access-control-allow-origin` and the browser blocks them. Check each hop from the Mac side first: `curl -sk https://localhost/votebot/v1/health/live` (200) and a websocket handshake to `wss://localhost/ws/chat` (101); then the same two against the dev domain.

**Rollback** is the one setting in step 1: `VOTEBOT_WS_URL=wss://mapapp.digitaldemocracyproject.org/ws/chat` and restart ddp-next returns the whole chat, socket and HTTP calls, to the production VoteBot 3.0 behind `mapapp`. The nginx changes in steps 2 and 3 are inert until the setting points at them; to undo the Mac side as well, remove `VOTEBOT_UPSTREAM` from the broker's `.env` and recreate only its nginx service (the default, the civic host's container, resumes, and the two locations answer 502 on the Mac again). `VOTEBOT_UPSTREAM` is a Mac-only override: no deployed host sets it. There is no rate limit on this path (VOTEBOT-14 holds the same open question for the civic host).

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=votebot --cov-report=html

# Run specific test file
pytest tests/unit/test_agent.py
```

### Code Quality

```bash
# Lint code
ruff check src/

# Format code
ruff format src/

# Type check
mypy src/votebot
```

## Architecture

```
votebot/
├── src/votebot/              # Chat/RAG only — sync & ingestion live in DDP-Sync
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration
│   ├── api/                  # API layer
│   │   ├── routes/          # Endpoint handlers
│   │   │   ├── chat.py      # POST /chat, /chat/stream endpoints
│   │   │   ├── websocket.py # WebSocket /ws/chat
│   │   │   ├── health.py    # Health checks
│   │   │   ├── content.py   # Content resolution
│   │   │   ├── features.py  # Feature-flag discovery
│   │   │   └── cache_admin.py  # Button cache admin
│   │   ├── schemas/         # Request/response models
│   │   └── middleware/      # Auth, logging
│   ├── core/                # Business logic
│   │   ├── agent.py         # Conversational agent
│   │   ├── retrieval.py     # RAG retrieval
│   │   └── prompts.py       # System prompts
│   ├── services/            # External integrations
│   │   ├── llm.py           # OpenAI client
│   │   ├── embeddings.py    # Embedding generation
│   │   ├── vector_store.py  # Pinecone operations
│   │   ├── web_search.py    # Tavily web search
│   │   ├── bill_votes.py    # Bill votes lookup (OpenStates)
│   │   ├── button_cache.py  # Redis-backed quick-action button cache
│   │   ├── webflow_lookup.py # Legacy index only: runtime Webflow CMS lookup (bill→org + org→bill + verification + gov-url write)
│   │   ├── broker_lookup.py # ddp-broker-py reads: org positions, LegBot analysis, concept poll, scorecards
│   │   ├── openstates_client.py # OpenStates request routing: DDP replica only, auth header shape
│   │   ├── redis_store.py   # Redis client for cross-worker state (thread mapping + pub/sub + active jurisdictions + bill version cache)
│   │   ├── query_logger.py  # Event & query logger (JSONL, date-partitioned, 3 event types)
│   │   └── slack.py         # Slack human handoff
│   └── utils/               # Utility modules
│       ├── timings.py       # Per-message phase timings for the query log
│       ├── federal_legislator_cache.py  # Federal legislator ID cache (only sync-adjacent file VoteBot still owns)
│       └── intent.py         # Two-level intent classification (primary + sub) with controlled enums
├── scripts/
│   ├── test_bill_votes_tool.py  # Bill votes tool tests
│   ├── rag_test_common.py       # Shared test infra (TestResult, VoteBotTestClient, reporting)
│   ├── rag_ground_truth.py      # Ground truth fetcher (Webflow CMS + OpenStates)
│   ├── test_rag_comprehensive.py # Orchestrated RAG test suite (delegates to modules)
│   ├── test_rag_quality.py      # Quality tests (static YAML + dynamic ground truth)
│   ├── test_rag_legislators.py  # Legislator-focused RAG tests (with page_context)
│   ├── evaluate_production.py    # Offline evaluation of production query logs
│   └── latency_report.py         # Percentiles of the query log's timing fields against the targets
├── tests/
│   ├── unit/
│   ├── integration/
│   └── load/
└── chat-widget/             # Embeddable chat widget
    ├── src/                 # Widget source files
    ├── dist/                # Built widget (ddp-chat.min.js)
    └── test.html            # Local testing page
```

## RAG Test Suite

VoteBot includes an orchestrated RAG test suite that validates response quality across all content types.

### Architecture

```
test_rag_comprehensive.py  (orchestrator — CLI, ground truth, delegates, unified report)
  ├── rag_test_common.py       (shared TestResult, TestReport, VoteBotTestClient, validation)
  ├── test_rag_legislators.py  (legislator tests with page_context)
  ├── rag_ground_truth.py      (ground truth fetcher from Webflow CMS + OpenStates)
  └── test_rag_quality.py      (static YAML tests + dynamic ground truth validation)
```

Each focused script is independently runnable via `__main__` and exports a unified `run_tests()` interface.

### Running the Full Suite

```bash
# Run all categories (legislators, DDP, out-of-system votes)
PYTHONPATH=src python scripts/test_rag_comprehensive.py

# Run specific categories
PYTHONPATH=src python scripts/test_rag_comprehensive.py --category legislators --category ddp

# Multi-turn conversations
PYTHONPATH=src python scripts/test_rag_comprehensive.py --mode both --limit 5

# With ground truth enrichment from OpenStates
PYTHONPATH=src python scripts/test_rag_comprehensive.py --with-openstates --limit 10

# Save JSON report
PYTHONPATH=src python scripts/test_rag_comprehensive.py --output test_report.json

# Dry run to see test plan
PYTHONPATH=src python scripts/test_rag_comprehensive.py --dry-run
```

### Running Individual Modules

```bash
# Legislator tests (preserves page_context)
PYTHONPATH=src python scripts/test_rag_legislators.py --sample-size 5 --mode both

# Quality tests (static YAML + dynamic ground truth)
PYTHONPATH=src python scripts/test_rag_quality.py --dynamic --limit 10
```

### CLI Options (Orchestrator)

| Option | Description |
|--------|-------------|
| `--category CAT` | Category to test (repeatable): bills, legislators, organizations, ddp, out_of_system_votes |
| `--mode MODE` | single, multi, or both (default: single) |
| `--limit N` | Max entities per category (default: 10) |
| `--jurisdiction CODE` | Filter by state code (e.g., FL, VA) |
| `--with-openstates` | Enrich ground truth with OpenStates data |
| `--api-url URL` | VoteBot API URL (default: http://localhost:8000) |
| `--output FILE` | JSON report output path |
| `--verbose` | Per-test detailed output |
| `--dry-run` | Show test plan without executing |

### Test Categories

| Category | Ground Truth | Description |
|----------|-------------|-------------|
| `bills` | Webflow CMS | Bill queries with optional ground truth validation |
| `legislators` | Webflow CMS | Legislator queries with page_context (critical for scoped retrieval) |
| `organizations` | Webflow CMS | Organization profile and position queries |
| `ddp` | None | DDP general knowledge (confidence/citation metrics only) |
| `out_of_system_votes` | None | Bills NOT in CMS (tests dynamic OpenStates lookup) |

### Benchmark Results (100-Document Sample, February 2026)

| Category | Passed/Total | Rate |
|----------|-------------|------|
| Bills | 310/312 | **99.4%** |
| Legislators | 290/300 | 97% |
| Organizations | 290/292 | **99.3%** |
| **Overall** | **890/904** | **98.5%** |

**Webflow CMS Runtime Lookup** (`WebflowLookupService`) fetches authoritative position data directly from CMS in both directions, bypassing Pinecone similarity thresholds:
- **Bill→Org positions**: 111/112 (99.1%) — up from 82.1% after Phase 4a-i, and 58.9% before
- **Org→Bill positions**: 99/99 (100%) — up from ~96% with Pinecone-only retrieval

Top jurisdictions (bills): MI 100%, WA 100%, VA 100%, FL 100%, US 100%, MA 100%, AZ 98%, UT 96%. All jurisdictions now ≥96%.

See [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md#failure-analysis-100-document-sample) for detailed failure analysis.

## WebSocket Smoke Test

`scripts/smoke_ws.py` opens `/ws/chat` the way the widget does and checks the streamed answer, citations and confidence for a list of bills. It needs no Webflow credentials and works against either index, so it is the check for the canonical-index cutover and for a rollback to `votebot-large`.

```bash
# The five-jurisdiction cutover check (FL, WA, US, VA, MI). The cases pick an embedded bill themselves
# (`discover`), so nothing needs filling in; discovery and --retrieval read the index and need the target's .env keys.
python scripts/smoke_ws.py --url wss://<votebot-host>/ws/chat --cases scripts/smoke_cases.json --retrieval

# Without --retrieval and discovery (cases that name their bill): citations-only isolation, no keys needed
python scripts/smoke_ws.py --url wss://<votebot-host>/ws/chat --cases my_cases.json

# Against the legacy index (skips the citation isolation and live-votes-tool checks, which are for the canonical index)
python scripts/smoke_ws.py --index legacy --cases my_legacy_cases.json
```

Per question it checks the frame order, a non-empty answer, `confidence >= --min-confidence`, and optional per-question assertions: `expect_any` / `expect_none` / `expect_regex` on the answer (use text the question does not contain, or the check passes on any reply), `min_citations`, and `expect_votes_tool`. **Votes are not embedded in the new index**, so a vote question must be answered by the live OpenStates tool: the `stream_end` frame carries `bill_votes_tool_used`, and `expect_votes_tool: true` fails the question if retrieval answered instead (asserted only with `--index canonical`; on the legacy index either path may answer). Bill isolation on the canonical index fails if a citation carries another bill's id, and a question that requires citations must have at least one that carries *this* bill's id, so zero evidence cannot pass.

With `--retrieval` it also checks that every chunk retrieved for the bill carries that bill's id, that the `--expect-types` document types are present (default `bill-text`), that `bill-text` chunks carry the `document_id` api-v3 calls current, and that the index holds **no** documents of the `--forbid-types` (default `bill-votes,bill-version-diff`, neither of which is embedded). That check first runs a positive control (a `bill-text` query through the same path must find something), so a wrong index, namespace or filter cannot pass it by returning nothing. `--retrieval` reads the index from the machine running the script, so it only proves the target if both use the same `PINECONE_INDEX_NAME`/`NAMESPACE` (the script says so when it runs). Without it the report says isolation was judged from citations only. A case may give only a `ddp_url` plus `--resolve-base` to resolve its page context through `/content/resolve`. The exit status is non-zero if any case fails; `--timeout` bounds each frame and `--turn-timeout` a whole question.

"What changed from the previous version" is not a smoke question: diffs are not in the index, so it cannot be answered from retrieval.

### Cutover wiring check

`scripts/cutover_check.py` checks what the smoke test does not: the wiring around the answers. It is read-only, sends no credential and takes only addresses. Each check runs only when its option is given (`--base` alone runs the readiness check); it prints PASS or FAIL per check and exits non-zero on any failure.

```bash
python scripts/cutover_check.py --base https://<votebot-host> --origin https://<site-host> \
  --ddp-url https://<site-host>/bill/<jurisdiction>/<session>/<bill id> \
  --forbid-link <dev site host> --require-link-prefix https://<site-host>/ \
  --csp https://<site-host>/ wss://<votebot-host> --csp-not https://<site-host>/ wss://<other-votebot-host>
```

It checks that `/votebot/v1/health/ready` is `healthy`, that `/votebot/v1/features` answers the allowed origin and not another, that one chat answer (and its citations) holds no link containing a forbidden text and at least one link starting with the production page address, and that the site's `Content-Security-Policy` `connect-src` lists the chat address the site was built with. Its logic is tested offline by `tests/unit/test_cutover_check.py` against local fakes. The steps that use it are in the ddp-infra runbook `RUNBOOK-votebot-cutover.md`.

The protocol itself is covered offline by `tests/unit/test_websocket_protocol.py` (handshake, streaming frames including `bill_votes_tool_used`, `context_update`, `ping`, `empty_message`, page-context hand-off to the agent), and the script's own logic by `tests/unit/test_smoke_ws.py`, which runs it against a local server with a faked agent.

## User Analytics & Production Monitoring

VoteBot uses an event-based logging system that captures user behavior, query outcomes, and conversation metrics for offline analytics and quality evaluation.

### Event Model

Three event types, all written to the same date-partitioned JSONL files:

| Event | When Emitted | Purpose |
|-------|-------------|---------|
| `message_received` | Server receives a user message, before processing | Tracks message arrival, visitor identity, page context |
| `query_processed` | Agent finishes processing and responds | Full behavioral/outcome record: intent, retrieval, grounding, fallback, confidence |
| `conversation_ended` | Conversation boundary detected or session disconnects | Summary: turn count, duration, handoff/fallback/retrieval-miss flags, terminal state |

### Identity Model

| Level | ID | Lifetime | Purpose |
|---|---|---|---|
| **Visitor** | `visitor_id` | localStorage (permanent, best-effort) | Cross-session device tracking |
| **Session** | `session_id` | sessionStorage (per-tab, 30-min timeout) | Visit-level intent |
| **Conversation** | `conversation_id` | Server-side (resets on boundary) | Multi-turn behavior |

`visitor_id` tracks browser instances, not people. It is generated client-side and sent in the WebSocket payload.

### Key Fields on `query_processed`

| Field | Description |
|-------|-------------|
| `timestamp` | ISO 8601 UTC timestamp |
| `visitor_id` | Persistent device identifier (localStorage) |
| `session_id` | Chat session identifier |
| `conversation_id` | `{session_id}:{n}` — resets on conversation boundary |
| `session_message_index` | Message position within session |
| `conversation_message_index` | Message position within conversation (resets per conversation) |
| `message` / `response` | User query and LLM response text |
| `primary_intent` / `sub_intent` | Two-level intent classification (central enum, keyword heuristics) |
| `confidence` | Response confidence score (0-1) |
| `retrieval_count` | Number of RAG chunks retrieved |
| `retrieval_sources` | Document types retrieved (normalized to controlled vocabulary) |
| `has_citations` / `citations_count` | Whether citations were surfaced and how many |
| `grounding_status` | `grounded`, `partial`, or `ungrounded` |
| `external_augmentation` | `none` or `web` |
| `web_search_used` | Whether OpenAI web search was invoked |
| `fallback_used` / `fallback_reason` | Whether RAG was insufficient and why |
| `handoff_triggered` | Whether human handoff was triggered |
| `error` / `error_type` | Whether processing failed and error category |
| `device_type` | `desktop`, `mobile`, or `tablet` (derived from User-Agent) |
| `entry_referrer` | Referring domain (first message per session only, null by design thereafter) |
| `page_url` / `scroll_depth` / `time_on_page` | Page engagement data from widget. `page_url` (and a `url` inside `page_context`) is logged as origin and path only, with no query string, fragment or credentials, since an address can carry a token and the entry also holds the client's ip and visitor id (VOTEBOT-63) |
| `first_token_ms` | Milliseconds from the agent starting the message to its first text (VOTEBOT-44; omitted when unset) |
| `phase_ms` | Per-phase durations in ms (for example `retrieval`, `button_cache`, `bill_broker_data`, `legislator_lookup`). Phases overlap, so they do not add up to the wait |
| `marks_ms` | Milliseconds since the message started at `model_call_start` and `first_token` |

The timing fields are written by the streaming path; the non-streaming `POST /chat` is not instrumented. Read the wait before the model from `marks_ms.model_call_start`, not by summing `phase_ms`.

### Conversation Boundaries

A new conversation starts when:
1. Explicit session reset
2. Inactivity > 10 minutes
3. Page type changes (bill → legislator, etc.)
4. Page ID changes within same type (only if previous conversation had a response)

### Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `QUERY_LOG_ENABLED` | Enable/disable query logging | `true` |
| `QUERY_LOG_DIR` | Directory for JSONL files | `logs/queries` |

### Offline Evaluation & Analytics

The evaluation script reads production logs, validates against Webflow CMS ground truth, and generates analytics reports:

```bash
# Evaluate today's queries
PYTHONPATH=src python scripts/evaluate_production.py

# Evaluate a specific date
PYTHONPATH=src python scripts/evaluate_production.py --date 2026-02-08

# Evaluate last 7 days, filtered by jurisdiction
PYTHONPATH=src python scripts/evaluate_production.py --days 7 --jurisdiction FL --verbose

# Filter to a specific visitor
PYTHONPATH=src python scripts/evaluate_production.py --days 30 --visitor v_a1b2c3d4e5f6

# Filter by event type
PYTHONPATH=src python scripts/evaluate_production.py --days 7 --event-type conversation_ended

# Re-classify sub_intent using current intent.py (useful after classifier changes)
PYTHONPATH=src python scripts/evaluate_production.py --days 7 --reclassify-intents

# Recompute has_citations using current detection patterns (useful after citation logger fixes)
PYTHONPATH=src python scripts/evaluate_production.py --days 7 --recompute-citations
```

The report includes:
- **Ground truth validation**: Pass rate per entity type (bill, organization, legislator)
- **Success tiers**: System success, citation-grounded success, heuristic answer success
- **Intent distribution**: Breakdown by `primary_intent` and `sub_intent`
- **Fallback analysis**: Fallback rate by reason, distinct from web search rate
- **Grounding distribution**: % grounded vs partial vs ungrounded, cross-tabulated with external augmentation
- **Conversation metrics**: Avg turns, drop-off rate, duration, terminal state distribution (from `conversation_ended` events)
- **Handoff rates**: At query, conversation, and session levels
- **Visitor metrics**: Unique visitors, queries per visitor
- **Device distribution**: Desktop vs mobile vs tablet
- **Confidence and citation analysis**: Low-confidence flagging, citation rates

## Opinion Elicitation (Exploratory)

A guided opinion-elicitation system — capturing voter opinions on legislation through natural conversation, using multi-position opinion vectors, Polis for clustering, Memberstack for accounts, and Catalist for voter verification — has been discussed as a future direction for VoteBot. There is no implementation in this repo (no code, routes, or dependencies for Jigsaw/Polis/Memberstack/Catalist exist under `src/`). The design docs and staged rollout plan now live in the ddp-infra repo alongside the rest of the fleet's `PLAN-*.md` files.

## Performance Targets

| Metric | Target |
|--------|--------|
| P50 Latency | < 2.5 seconds |
| P95 Latency | < 5 seconds |
| First Token (streaming) | < 1.5 seconds |
| Availability | 99.9% uptime |
| Concurrency | 1,000+ simultaneous |

### Latency

What keeps the wait before the model short (VOTEBOT-45 to 51; the code names are in [primitives.md](primitives.md)):

- Independent retrieval queries of a message run concurrently, and a message's text is embedded once (a bounded in-memory cache of 128 query embeddings, plus sharing of a request still in flight).
- On the streaming path, the lookups that do not read retrieval's result (bill info, legislator, broker data, organization positions, dispute verification) start together with retrieval and share one 8-second budget, so the wait is the slowest, not the sum.
- The party roster used for vote breakdowns is refreshed in the background (served stale after 1 hour, one refresh per jurisdiction), and the federal one is fetched at startup.
- At startup, Pinecone and the embedding client are warmed in a background task that never delays or stops startup.
- One long-lived HTTP client serves OpenStates and Congress.gov, and a bill missing from the asked session is looked up in older sessions together.
- `/health/ready` makes at most one model call and one Pinecone query a minute (per process).

Per-phase timings are in the query log (see `query_processed` above); `scripts/latency_report.py` reads them.

### Measured (VOTEBOT-53, dev, 2026-10-27)

How to read the timing: `scripts/latency_report.py --log-dir <query log dir> --days 7` prints p50 / p90 / p95 and the sample size of `duration_ms`, `first_token_ms`, the wait before the model is asked (`model_call_start`) and every phase, cut by page kind, live bill lookup, button and cache hit, and says which of the targets above are met. Phases overlap since VOTEBOT-45 and VOTEBOT-47, so they do not add up to the wait: read `first_token_ms` and `model_call_start`. The cuts overlap too (a message can be in several).

The check below ran two instances side by side on the Mac Studio dev box (real gpt-4.1 and Pinecone; the broker and api-v3 are on localhost, so those lookups are faster than in production), asking the same 11 kinds of question twice each (plain, organization, vote and status with the live lookup, typed pros and cons, "what changed", the status button, a home page and a list page, plus the summary and pros-and-cons **buttons**), **alternating** between them so network and OpenAI conditions affect both alike. **Before** is `main` at `18fce1e`. **After** is `main` plus the heads of the VOTEBOT-45 to 52 branches (`fcdbd5a`, `89bf647`, `eac7a64`, `a384612`, `49f7908`, `0cfe024`, `f48efb4`, `741c1dc`), run from the merged tree `b8338205a949` (a local scratch merge, not pushed; the tree id identifies the code). The two cacheable buttons (summary, pros and cons) are **left out of every number below**: both instances shared a button cache, so the second to ask got a saved answer. That leaves n = 18 messages per instance, the same 18 questions on both sides, in the log figures and in the client figures alike. The log figures are what `scripts/latency_report.py --skip-button summary --skip-button pros_cons` prints for each instance's own query log; the client figure is send-to-first-chunk timed by the test client.

| Metric | Target | Before | After | After vs target |
| --- | --- | --- | --- | --- |
| First token, p50 (query log, server side) | < 1.5 s | 1.65 s | **1.17 s** | met |
| First token, p50 (client: send to first chunk) | | 1.66 s | 1.18 s | |
| First token, p95 (query log) | | 2.16 s | 1.89 s | |
| Wait before the model is asked, p50 (query log, `model_call_start`) | | 854 ms | **357 ms** | |
| End to end, p50 (query log) | < 2.5 s | 3.69 s | 3.06 s | **not met** |
| End to end, p95 (query log) | < 5 s | 6.57 s | 6.69 s | **not met** |

The log's `first_token_ms` starts when the agent starts the message, so the visitor's own wait is a little longer than the log says (1 to 2 hundredths of a second on this box, where the websocket is local; the production agent measured about 0.24 s from the frame arriving to the agent starting on 2.0).

By question, the median first token (client) fell most where several lookups used to run one after another: organization question 2.21 s to 1.42 s, status 1.84 s to 1.15 s, "what changed" 1.47 s to 0.99 s, typed pros and cons 1.55 s to 1.15 s, list page 1.67 s to 1.25 s. A plain bill question (1.58 s to 1.55 s) and the home page (1.42 s to 1.39 s) did not move: for them the model's own start dominates.

What this does not show: **production traffic** (the timing fields have been in production since 2026-10-28 01:21 UTC, `740fc1d`, so the host's `/opt/votebot-logs/queries` has no earlier baseline: run `scripts/latency_report.py` on it after a few days of real traffic and keep the SHA), the 100-client load (the VOTEBOT-35 harness stubs the model), and anything beyond a small sample (18 per instance; p95 on that is decided by the slowest one or two messages).

Which targets are reachable: about 2.9 s of a median answer is the model writing it (2.0 fit: about 1.3 s fixed plus 2.5 s per 1,000 characters), and the plain bill question writes about 3,700 characters, so an end-to-end p50 under 2.5 s is not reachable for long answers whatever VoteBot does. **First token is the target VoteBot's own work controls.** **Decided 2026-10-29 (Ramon):** keep "first token p50 < 1.5 s" and add "first token p95 < 2.5 s" (1.91 s on the dev box), and read end to end by answer length; the 7-day production report (VOTEBOT-43) is read against these.

## Troubleshooting

For common issues and diagnostic procedures, see [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md). This includes:

- Human handoff messages dropped in multi-worker deployment (Redis cross-worker state)
- Wrong legislator returned on Webflow pages (slug→ID resolution)
- Legislator vote lookups not working
- Corrupted legislator-votes documents (chunk boundary parsing issues)
- Organization retrieval issues (bill→org, org→bill, org type detection)
- Bill identifier extraction (HJR, SJR, HCR, SCR patterns)
- Organization chunk data quality (aggressive chunking)
- Webflow CMS verification on disputes (bill, legislator, organization pages)
- Missing data in search results
- Federal legislator cache issues
- Pinecone index diagnostics
- RAG test suite diagnostics and benchmarks
- Full index rebuild procedures
- Chat widget truncated on mobile (send button cut off due to layout viewport expansion on content-rich host pages — fixed with `screen.width` mobile detection)
- Missing line breaks in responses (three bugs: SDK block-boundary whitespace loss → `_join_response_blocks()`; intermittent model bullet formatting → system prompt; widget markdown parser paragraph/list bugs → `chat-widget/src/ui.js`)
- Production query monitoring (JSONL logging, offline evaluation)
- Wrong-state lookups, false "dispute" detection, and links that do not open on the new index (VOTEBOT-23 to 30), with the log lines that tell them apart
- Batch sync progress reporting and checkpoint/resume after worker crash
- Large PDF memory management (incremental embed+upsert, gc per bill, page limit)
- DDP-Sync issues (Redis health check, trigger endpoints)

## Contributing

1. Create a feature branch
2. Make your changes
3. Run tests and linting
4. Submit a pull request

## License

This project is open source and available under the [MIT License](LICENSE).
