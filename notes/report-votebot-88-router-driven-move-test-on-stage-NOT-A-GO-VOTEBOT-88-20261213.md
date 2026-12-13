# REPORT (NOT A GO): VOTEBOT-88 client-side bill-to-bill move test on the stage site

What I need from you: nothing to run.

Authority: Ramon's relayed answer in note 8684f64 ("Yes, 2 more messages (Recommended)"): one launch, stage site only, exactly two chat messages, one per bill page. The file name says "router-driven" because that was the first plan; the move that ran is a REAL user click (below).

## Method change, stated plainly
The PM first asked for a programmatic router push. While I was preparing that, Website Upgrades (via the PM) pointed out the real client-side route: the header search box suggestion list (picking a suggestion calls the site's router; Explore rows, the results page and chat links are plain anchors, which do full loads). I stopped the first launch during its Explore search step, before any bill page was opened, before any navigation to a bill and before any chat message, and re-launched ONCE with the suggestion route. So two launches were started, the first killed with 0 messages and 0 bill navigations (the retry the brief allowed). No programmatic push, fiber walk or pushState was used. The move was a real user-style click on a header-search suggestion, not a programmatic call.

## Gate (no chat)
Stage scripts still carry the page-sync code: plain GETs of the 21 script files on the Explore page show `context_update` (1 file) and `page_context` (6 files).

## Dry run (before any message)
Bill A = HR 7567 "Farm Food and National Security Act of 2026". Set `window.__marker`, 1 navigation entry. Typed "Stop Insider Trading" in the header search, waited for the suggestions, clicked the suggestion for Bill B = HR 11235 "Stop Insider Trading Act" (the first suggestion with that title; HR 11142 was the second). Result: page showed B, marker survived, navigation entries still 1, 0 load events. Browser back: A shown, marker survived, 0 load events.

## Real sequence (one browser, one context, one page)
1. Opened A, chat opened, message 1: "Summarize this bill". Reply finished (about 12 s). Waited 25 s.
2. Clicked the same header-search suggestion for B. Marker survived, navigation entries 1, 0 load events, page showed B.
3. Waited about 26 s, message 2: "Summarize this bill".

Outgoing WebSocket frames (types, keys, ids only; ping frames left out):
- user_message at t0: keys message, page_context, visitor_id, page_url, scroll_depth, time_on_page; page_context id HR 7567, ocd_bill_id c61f187a-...
- context_update at about +40 s (right after the click, no reload): key page_context; page_context keys type, id, title, jurisdiction, session, ocd_bill_id; id HR 11235, ocd_bill_id c19e299e-...
- user_message at about +65 s (message 2): page_context id HR 11235, same ocd_bill_id.
So a page_context frame for B went out after the move and before message 2, without a reload.

## Verdicts
- Second reply describes bill B (Stop Insider Trading Act, HR 11235: member trading limits, 7 to 14 day sale notice, fee of $2,000 or 10% plus gain, effective 180 days after enactment). Its text has no trace of bill A (farm bill). The first reply stays above it in the chat history, as expected.
- Client-side move: PASS (marker, navigation entries and load events all show no reload).
- Page sync: PASS (context_update then user_message carry B).
- Internal lines (requires_human etc.): none in either reply.
- The widget showed no "You're now viewing ..." line; it showed "Welcome! I can answer detailed questions about Stop Insider Trading Act (HR 11235)." instead, plus an extra repeated welcome line for A after the dry-run back step (cosmetic: welcome lines from the dry run remain in the history).

Messages used: 2 of 2. No further stage chat needed for VOTEBOT-88.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
