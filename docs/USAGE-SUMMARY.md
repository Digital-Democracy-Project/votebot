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

## Turning it on (production)

Production's `.env` is written only by `infrastructure/render-env.sh`, in full on every run, so a hand edit is lost.

1. **Create two keys in the VoteBot secret** (the one `render-env.sh` reads): `usage_summary_token` (what the monitor sends as
   the bearer token) and `usage_summary_salt` (key of the visitor hash). A person with write access to Secrets Manager does
   this, never an agent and never through a note. The host role only reads, so it cannot. Use only letters, digits and
   `. _ ~ + / = : @ -`.
2. **The switch** is `USAGE_SUMMARY_ENABLED=true` in `infrastructure/docker/prod.env.defaults`. It does nothing alone: the
   script writes `USAGE_SUMMARY_TOKEN` and `USAGE_SUMMARY_SALT` only when BOTH keys are present and non-empty (neither or one
   alone: neither is written, and for one alone a warning names the missing key, never a value), and the code answers 404
   unless the switch, the token and the salt are all set (`usage_summary_active`).
3. Run `render-env.sh --check` (it lists the two names only if it would write them), then the script, then recreate the
   container (a restart ends open chats).
4. **Checks:** with the secret keys not yet created the route answers 404 (the switch alone does nothing); once both exist,
   a request with no or a wrong token gets 401 and the right token gets the aggregates. A 404 after the steps above means the
   pair was not both written: read the script's warning.
5. **Rollback:** remove the two secret keys, or set `USAGE_SUMMARY_ENABLED=false` in the defaults, render, recreate.
