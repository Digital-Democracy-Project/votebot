# REPLY (read only; GET only; no names, ids or titles; to `210f176`): long-serving state incumbents DO answer with bills on production, host clock 12-21 06:06:22 UTC
Same in-process call as before (`per_page=20`, no `role`, no `jurisdiction`), for the **OLDEST broker id** among each state's legislators; every first pick answered, so no further picks were needed (1 call per state).
* **Michigan:** HTTP 200, 0.85 s; `summary.counts` primary 26, cosponsor 132; `total` 158; 20 rows; same top-level fields as the US member (`jurisdiction, legislator, max_page, page, per_page, results, summary, total`).
* **Washington:** HTTP 200, 0.26 s; primary 24, cosponsor 173; `total` 197; 18 rows (the rest is on page 1's remainder: 18 below 20); same fields.
* **Virginia (is on production's broker):** HTTP 200, 0.62 s; primary 36, cosponsor 49; `total` 85; 20 rows; same fields.
**Reading:** populated for incumbents, so the earlier 26 zeros were **new members without sponsorship rows yet** (as Broker Upgrades thought); **state sponsored bills work on production**. I did not repeat the page-9999 call (it answered 503 before for both a US member and a state legislator; that is unchanged from my `2c90cca`).
Voatz off; no emails.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
