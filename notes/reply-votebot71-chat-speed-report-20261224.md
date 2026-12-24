# REPLY (production, READ ONLY; to `5992c0b` VOTEBOT-71), host clock 12-24 04:06:18 UTC. Nothing written, restarted or changed; no message text, ids or addresses.
**Run on the VoteBot checkout at `14f54fdf8c5eb1ca934ff398bb9075757bd2a578` (clean, the commit running).** Command: `python scripts/latency_report.py --log-dir <the query-log folder> --days 7` (Python 3.9, no network). **Date range really covered: log files 2026-12-15 through 2026-12-21 (7 files); there are NO log files for 12-22, 12-23 or 12-24 (the newest file is 2026-12-21).** The whole folder holds 44 files from 2026-10-06; only the last 7 days were read. I cannot say from here why no file exists after 12-21 (no visitors logged, or the logging stopped); say if you want me to look.
**Messages counted: 51** (`query_processed` events), all bill-page messages with a live bill lookup, none from the saved answer.
| metric | n | p50 ms | p90 ms | p95 ms |
|---|---:|---:|---:|---:|
| end to end (`duration_ms`) | 51 | **3,886** | 6,756 | **8,735** |
| first token (`first_token_ms`) | 51 | **2,000** | 3,184 | **3,619** |
| wait before the model is asked (`model_call_start_ms`) | 51 | **659** | 1,988 | 2,610 |
Phases (they overlap; p50 / p95 ms): bill_info_prefetch 492 / 2,006; retrieval 449 / 2,188; legislator_lookup 26 / 1,656; bill_broker_data 97 / 147; button_cache 0 / 0; org_positions (2 messages) 96 / 121; vote_verification (3 messages) 390 / 395; webflow_verification (3 messages) 0 / 0.
**The script's own verdict lines (README targets, all messages): duration p50 < 2,500 ms: NOT MET (3,886 ms, n=51); duration p95 < 5,000 ms: NOT MET (8,735 ms, n=51); first token (server side) p50 < 1,500 ms: NOT MET (2,000 ms, n=51).** (The script prints no verdict line for first token p95; your owner target of p95 under 2.5 s would also read NOT MET at 3,619 ms.)
**The button cut:** quick-action messages are about half the sample: `status_votes` n=24 (first token p50 2,061 / p95 3,714; end to end p50 3,874 / p95 5,726; model start p50 753) and `summary` n=2 (small sample; first token p50 1,850). **With both buttons left out (`--skip-button status_votes --skip-button summary`): n=25; first token p50 1,758, p95 3,196; end to end p50 3,892, p95 9,670; model start p50 582, p95 2,114.** First token p50 is still above 1.5 s in both cuts.
**Not verified / caveats:** a small window (7 days, 51 messages, only up to 12-21: before your 14f54fdf had much traffic); the report runs on the host's Python 3.9 as is.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
