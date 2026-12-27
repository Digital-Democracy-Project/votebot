# Usage summary (VOTEBOT-125)

A read-only route that lets a monitor (the CAMS watcher) alert on concerning VoteBot usage. **Off by default.** It returns
aggregates only: no message text, no IP, no session id, no raw visitor id.

## Route

`GET /votebot/v1/usage-summary?minutes=N` with `Authorization: Bearer <usage_summary_token>`. `N` is clamped to 1..60
(default 15).

- Feature off, or the token or the salt empty: **404**, the same answer as a route that does not exist (fail closed).
- Missing or wrong token: **401** (constant-time compare).
- Otherwise 200 with the fields below.

## Settings (env names are the upper-case setting names)

| Setting | Default | Meaning |
|---|---|---|
| `usage_summary_enabled` | `false` | master switch |
| `usage_summary_token` | empty | the bearer token the monitor sends (not the chat `api_key`) |
| `usage_summary_salt` | empty | key of the visitor hash; keep it secret and stable (a new salt changes every hash) |

With nothing configured a release behaves as before: the route answers 404, nothing is written to Redis, no log line is added.

## Fields

`generated_at`, `minutes`, `messages`, `errors`, `errors_by_type` (by the query log's `error_type`), `distinct_visitors` (a count),
`top_visitors` (up to 3: `visitor_hash`, `messages`), `tokens_in`, `tokens_out`, `tokens_unsplit` (non-streaming answers,
which report one total), `tokens_unavailable` (streamed answers whose provider call reported no usage: they add 0 tokens, so a
cost alert must treat a high value as "tokens unknown", not "cheap"), `first_token_ms` (`p50`, `p95`, `samples`).

`visitor_hash` is the first 12 hex characters of HMAC-SHA256(salt, visitor id): stable for one salt, not reversible.

## Where the numbers live

VoteBot's own Redis, written from `VoteBotAgent._log_query` (the one place every answer passes, streamed or not): per-minute
keys `votebot:usage:<minute>:c` (counters), `:v` (hashed visitor -> messages, about 500 a minute: a best-effort bound, not atomic; at most a few in-flight requests over it) and `:f` (first-token
samples, last 200 a minute), each expiring after about 70 minutes. Nothing parses the query log. Every write is
fire-and-forget: a Redis error is swallowed with one warning every 5 minutes and the chat is unaffected.

Streamed token counts come from the provider's own usage report (VOTEBOT-119's `answer_usage` tally, now carried on the final
stream chunk); the request is unchanged.
