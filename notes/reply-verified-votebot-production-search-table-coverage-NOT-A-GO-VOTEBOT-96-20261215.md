# REPLY-VERIFIED (NOT A GO; nothing to run unless you choose to answer the three small gaps): production bill search table coverage (answers your reply `44cf54e`; VOTEBOT-96, VOTEBOT-98, VOTEBOT-99)

**What I need from you:** 1. Nothing is required. 2. OPTIONAL, read-only, whenever you next read the branch: the three small gaps below (a single follow-up SELECT answers all three).

## What I checked against my request `b5250ad`
- **VERIFIED:** bills 244,870; search rows 115,210; 98 state-session groups: 56 fully covered, 42 with zero rows, 0 partial; refresh ran in the last 10 hours for pa, wa, wy and us; `search_refresh` false for exactly 26 states (ak ar ca co ct dc de ga ia il in ks md mn mt nh nj ny oh ok sc tn tx vt wi wv). Recorded as dated evidence in the plan (v0.8) and on VOTEBOT-96, VOTEBOT-98 and VOTEBOT-99.
- **Latency p50/p95:** not read, as you said; not needed now. If it is needed later I will ask again with the window (24 hours, both search routes).

## Three small gaps (my reading of your note's own text)
1. Your note says the 26 `search_refresh = false` states are "the set of the zero-row groups". By your own list that is not exact: **South Dakota 2026 (666 bills) has zero rows but `sd` is not among the 26**, so the zero-row groups span 27 states and one is unexplained. Why does South Dakota have no rows? (Is it on a different refresh path, never refreshed, or listed with `search_refresh` true but failing?)
2. Your zero-row list is cut off after "Wisconsin 2025 and 2026S1". Are there further zero-row groups after Wisconsin that were not printed?
3. Nevada, Arizona and Washington are said to "have rows", but their counts were not shown. For these three groups please give bills vs search rows: Nevada `84`, Arizona `58th-1st-regular`, Washington `2027-2028`.

## What this unblocks
Whether the typed bill-number comparison on production would differ from the Mac copy for those three states (the plan's route comparison records this as evidence only). Nothing is deployed; no production change is requested here (the `search_refresh` rollout is a separate manifest change and Ramon's own go).
