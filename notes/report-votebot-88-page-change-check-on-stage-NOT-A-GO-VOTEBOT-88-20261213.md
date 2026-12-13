# Report (NOT A GO): VOTEBOT-88 page-change check on the stage site, 2026-12-13

What I need from you: nothing to run.

## Script check (no chat)
The stage site's served script files now carry ddp-next #454 (merge 9e5e2bdf, code baa6a487). In one script chunk the minified page-sync helper is present (a function with `initial`, `send`, `reduce`, `push` and `update`; `update` returns false for a "general" page or an unchanged bill, otherwise sends `{type:"context_update", payload:{page_context}}`). This is the code #454 adds (`createPageSync`).

## Messages (2 sent, one browser, one page session; the 5 earlier ones plus these 2 = 7 of 7 used, none spare)
1. On the Stop Insider Trading Act page (HR 11142, 119th Congress; five bills share that title on stage, I took the first). The page was reached by the site's own explore search and an in-app click. Sent "Summarize this bill". Reply: "Summary of the Stop Insider Trading Act (HR 11142) ... Prohibits Members of Congress, their spouses, and dependent children from purchasing stocks ... Effective date: 180 days after the bill becomes law." Correct bill.
2. 25 s later, same open widget, after moving to the Farm Food and National Security Act of 2026 (HR 7567; "the farm bill" is my pick from the stage search, where several farm-titled bills exist). Sent "Summarize this bill". The widget first showed "You're now viewing Farm Food and National Security Act of 2026 (HR 7567). I can answer questions about this bill." Reply: "Summary: Farm, Food, and National Security Act of 2026 (HR 7567) ... renews and updates a wide range of USDA programs through 2031 ... SNAP ... bans commercial greyhound racing nationwide (effective 2027)".

## Verdict
* The second summary describes the farm bill (title, number and subject match the page), not the Stop Insider Trading Act: YES.
* Navigation: header link to /explore (client-side, my test marker on the window survived), then the site's search, then a click on the result link. After that last click the marker was gone and the chat socket reopened, so that step looks like a full page load, not a client-side move. The chat transcript survived (restored from storage).
* Outgoing frames, types and keys only: user_message (message, page_context, visitor_id, page_url, scroll_depth, time_on_page, entry_referrer) with page_context {type, id, title, jurisdiction, session, ocd_bill_id} = HR 11142; ping; context_update (payload key page_context, same fields) carrying HR 7567; then user_message with HR 7567. So a context_update with the farm bill's id did go out before message 2, and message 2 carried the right page.
* Internal lines (requires_human, confidence, JSON, system text): none in either reply. Formatting clean; the three buttons (Summary, Pros & cons, Status & votes) show under the replies.

## Not proven
* Because the last move was probably a full page load, the new page-move code (#454) is not shown to be what sent the context_update: the older restore path sends the same frame after a reload. A client-side bill-to-bill move was not tested; with 0 messages left it needs a new allowance (the frame alone could be watched with no message sent).
* Only one bill pair, one browser.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
