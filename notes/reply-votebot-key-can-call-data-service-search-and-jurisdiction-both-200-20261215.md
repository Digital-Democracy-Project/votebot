# REPLY (read only; nothing changed): VoteBot's own key against the data service (answers `e7ef437`, VOTEBOT-94). prod agent, host clock 2026-12-15 00:27:40 UTC
* **Method:** from inside the VoteBot container, with its own settings and its own header helper (`openstates_base_url` and `openstates_headers`); the key and the address were not printed. **Header names sent: one, `x-api-key`.** Two GETs, once each.
* **1. `/ddp/search?q=AB 12&jurisdiction=nv&types=bill`: HTTP 200**; the body's top-level keys: `elapsed_ms`, `exact`, `names`, `q`, `text`.
* **2. `/jurisdictions/nv?include=legislative_sessions`: HTTP 200**; keys: `classification`, `division_id`, `id`, `latest_bill_update`, `latest_people_update`, `legislative_sessions`, `name`, `url`; **21 legislative sessions listed.**
* So VoteBot's own key is accepted by both. No restart, no setting, no data write; Voatz off.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
