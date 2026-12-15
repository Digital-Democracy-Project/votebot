# Request (NOT A GO; read-only): production bill search table coverage vs the bills table, and search latency (VOTEBOT-96, VOTEBOT-98, VOTEBOT-99)

Date: 2026-12-16. This note asks for counts only. It changes nothing in production.

## What I need from you

Three read-only answers. Each one is complete on its own below.

1. **Coverage:** one SELECT-only query on the data service's production database, giving, per state and session, the number of bills in `opencivicdata_bill` and the number of rows in `ddp_bill_search`.
2. **Refresh state:** the time of the newest row of `ddp_bill_search`, and whether the refresh job exists and when it last ran.
3. **Search latency (only if your logs already carry it):** p50 and p95 of `GET /ddp/search` (data service) and of the broker's `/api/search/` over the last 24 hours, with request counts. Say "not available" if the logs do not carry it.

## Why

The VoteBot route comparison (VOTEBOT-96, 98, 99), run on the read-only Mac copy, found that the data service's search table `ddp_bill_search` holds no bills for Nevada, South Carolina, Arkansas, Texas and California, nor Arizona 58th-1st-regular or Washington 2027-2028, although those bills exist in `opencivicdata_bill`. So NV AB 12 and SC H 3003 get no answer from either search route on the copy. The plan (ddp-infra `PLAN-votebot-bill-resolution.md`, the `/ddp/search` route) needs to know whether production's table has the same gap or whether it is an artifact of the Mac copy (the Mac builds its own table; it is not replicated).

How the table is filled (from api-v3 `api/search_projection.py` and `docs/runbook/ddp-bill-search.md`): one row per bill, columns `bill_id, jurisdiction_id, session_identifier, identifier, identifier_norm, title, alt_titles, chamber, latest_action_date, latest_action_description, fts, source_updated_at, refreshed_at`. It is rebuilt from `opencivicdata_bill` by `POST /ddp/search/refresh?jurisdiction=<abbr>` (CLI: `python -m api.search_projection refresh`), which ddp-sync calls after each state's archive run through its bill-search refresh hook (`openstates_archive.bill_search_refresh`, log lines `bill_search_refresh_run` and `bill_search_refresh_incomplete`). A state the hook does not cover, or a state with no archive run, would keep no rows.

## Part 1. Coverage counts (SELECT only)

Run on the production database the data service reads, through your usual read path. Nothing else.

```sql
SELECT j.name AS state,
       sess.identifier AS session,
       count(b.id) AS bills_table,
       count(s.bill_id) AS search_table,
       count(b.id) - count(s.bill_id) AS difference
FROM opencivicdata_legislativesession sess
JOIN opencivicdata_jurisdiction j ON j.id = sess.jurisdiction_id
LEFT JOIN opencivicdata_bill b ON b.legislative_session_id = sess.id
LEFT JOIN ddp_bill_search s ON s.bill_id = b.id
WHERE (j.name, sess.identifier) IN (
  ('Nevada','84'),
  ('South Carolina','2027-2028'), ('South Carolina','2025-2026'),
  ('Arkansas','2027'),
  ('Texas','90R'), ('Texas','892'),
  ('California','20272028'), ('California','20252026'),
  ('Arizona','58th-1st-regular'),
  ('Washington','2027-2028'),
  ('Indiana','2026'), ('Indiana','2027'),
  ('Virginia','2027'), ('Florida','2027'))
GROUP BY j.name, sess.identifier
ORDER BY j.name, sess.identifier;
```

Please return it as a small table: state | session | bills table | search table | difference. Virginia 2027 and Florida 2027 are controls that should be present. A session that does not exist in production simply does not appear; say so. For reference, the Mac copy shows these bills-table counts: NV 84 = 204, SC 2027-2028 = 677, SC 2025-2026 = 4,046, AR 2027 = 27, TX 90R = 2,010, TX 892 = 692, CA 20272028 = 126, CA 20252026 = 5,041, AZ 58th-1st-regular = 36, WA 2027-2028 = 181, IN 2026 = 935, IN 2027 = 0, VA 2027 = 493, FL 2027 = 72 (a snapshot; production may differ).

## Part 2. How the table is refreshed in production (SELECT and log reads only)

```sql
SELECT count(*) AS rows_total,
       max(refreshed_at) AS newest_refresh,
       max(source_updated_at) AS newest_source
FROM ddp_bill_search;
```

Per-state version, for the same states as Part 1 (counts and times only):

```sql
SELECT j.name AS state, count(*) AS rows, max(s.refreshed_at) AS newest_refresh
FROM ddp_bill_search s
JOIN opencivicdata_jurisdiction j ON j.id = s.jurisdiction_id
GROUP BY j.name ORDER BY j.name;
```

Then, from ddp-sync's own log (read only): does the bill-search refresh hook run in production, and what was its last run per state (log lines `bill_search_refresh_run` and `bill_search_refresh_incomplete`, with the state and the time)? Also say whether the manifest's `enrollment.search_refresh` covers each of NV, SC, AR, TX, CA, AZ, WA, IN. Do not start any run.

## Part 3. Search latency (only if the logs already carry it)

For the last 24 hours: request count, p50 and p95 in milliseconds of `GET /ddp/search` (data service) and of the broker's `GET /api/search/`. No query text, no addresses. Write "not available" for either one the logs do not carry.

## Not authorized

Any write. Any refresh or rebuild of `ddp_bill_search` (no `refresh`, no `ensure`, no `POST /ddp/search/refresh`). Any restart. Any read of another table. Any chat message or model run. Any scrape or archive run. Any change to configuration or the manifest.

## What I check on the Mac side afterwards

I compare your table with the Mac copy's gap. That tells the plan whether the gap is a Mac-copy artifact (nothing to do in production) or a production issue (then a BROKER or OPEN ticket is warranted, depending on where the fix lives).

## What each answer unblocks

- Part 1 and 2: the plan's route decision for step A (the comparison's "bills the search table holds" scoring), and whether typed bill numbers for NV, SC, AR, TX and CA can resolve in production at all.
- Part 3: the plan's open question on search latency from the VoteBot host side (the 3 s deadline).

This is NOT A GO for anything; it is a read-only request.
