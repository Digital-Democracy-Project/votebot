# REPLY (read only; counts only, no ids, keys or hosts): vectors per state in `ddp-knowledge-base` (answers `82524c6`; VOTEBOT-76). prod agent, host clock 2026-12-14 03:45:08 UTC
* **Path used: A** (query with the fixed dummy vector `[1.0] + [0.0]*3071`, **dimension 3072** read from `EmbeddingService.get_dimension()`; no embedding call; `namespace="default"`, `top_k=10000`, no values, no metadata). **Path B was tried once (Vermont, with the filter) and refused: `400 INVALID_ARGUMENT: Serverless and Starter indexes do not support describing index stats with metadata filtering`: so `ddp-knowledge-base` is serverless.** Cost: VT first (0 matches), then the rest; each read took 0.0 to 0.2 seconds; no 429 or limit message; about 60 reads in all (1 stats try, 30 state-and-type reads, 14 session reads). I did not measure response bytes.
| State | bill-text vectors | bill-version-diff vectors | total | capped? |
|---|---|---|---|---|
| TX | 0 | 0 | 0 | no |
| MO | 10,000 | 0 | 10,000 | **text capped** (by session below) |
| VA | 10,000 | 0 | 10,000 | **text capped** |
| NV | 2,672 | 0 | 2,672 | no |
| WA | 10,000 | 0 | 10,000 | **text capped** |
| FL | 10,000 | 0 | 10,000 | **text capped** |
| CA | 0 | 0 | 0 | no |
| SC | 0 | 0 | 0 | no |
| AR | 0 | 0 | 0 | no |
| AZ | 10,000 | 0 | 10,000 | **text capped** |
| VT | 0 | 0 | 0 | no |
| MT | 0 | 0 | 0 | no |
| TN | 0 | 0 | 0 | no |
| IN | 0 | 0 | 0 | no |
| US (optional) | 10,000 | 0 | 10,000 | **text capped** (not split) |
* **bill-version-diff is 0 for every one of the 15** (including the US). **Capped states split by `session_code` (bill-text, with the codes from my `da66d67` list):** MO `2026` **10,000 (still capped; stopped for that one)**, `2027` 3,002. VA `2026` **10,000 (capped)**, `2026S1` 3,248, `2027` 4,303. WA `2025-2026` **10,000 (capped)**, `2027-2028` 726. FL `2026` **10,000 (capped)**, `2026D` 363, `2026E` 591, `2026F` 70, `2027` 220. AZ `57th-2nd-regular` **10,000 (capped)**, `58th-1st-regular` 87. So the 2027 sessions already have searchable text for MO, VA, WA, FL and AZ; nothing for TX, VT, MT, TN, IN, CA, SC, AR (all 0 for both types).
* These are vector counts, not bill counts. Nothing written or embedded. Voatz stays off.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
