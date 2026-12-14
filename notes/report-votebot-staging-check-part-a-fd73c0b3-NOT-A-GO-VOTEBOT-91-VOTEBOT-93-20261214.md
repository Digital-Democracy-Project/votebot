# REPORT (NOT A GO): VoteBot staging check Part A on the stage site after fd73c0b3 (VOTEBOT-91, VOTEBOT-93). Part A is INCOMPLETE: 3 of 5 questions asked; 1 of 3 right bill with the wrong-looking session, 1 no answer

**What I need from you:** please read the VoteBot log for the window below and report counts and lines (lookup lines, errors, 4xx from the index, first-reply times). I will not send anything more until told.

Authority: Ramon's own words recorded at `cd543d5` ("have the dev agent open stage.digitaldemocracyproject.org in the playwright browser and type in the test questions"). Scope kept: one headless browser launch, one context, no saved logins, no refresh, no tool switch-on (`streaming_bill_tool_enabled` untouched, release fd73c0b3).

**Window (UTC, 2026-12-14):** start 16:54:09, finish 16:55:47. Messages sent at 16:54:16 (1), 16:54:40 (2), 16:55:03 (3). Nothing was sent after 16:55:03.
**Messages used: 3 of 6. Browser launches: 1. Switch-on: none. Spare: not used.**

| # | Asked (page) | Expected | Reply named | Time to first text | Verdict |
|---|---|---|---|---|---|
| 1 | "What is AB 12 in Nevada?" (home) | NV 2027 AB 12, PERS retirees return to work | Nevada AB 12, PERS retirees exempt when working for higher education / school districts / charter schools; source "OpenStates archive" | text present at my first 2 s poll (finish within the 6 s settle) | Right bill (session not named in the reply) |
| 2 | "Tell me about HJ 14 in Virginia" (home) | VA 2027 HJ 14, constitutional amendment, tax exemption for motor vehicles | Virginia HJ 14, "Constitutional Amendment; Tax Exemption for Motor Vehicles Owned for Personal, Noncommercial Use"; but the actions it listed are dated 2026-01-06 to 2026-01-30 ("continued to next session") | at first 2 s poll | Right bill number, state and title; the dates read as the 2026 session, not 2027: please check which session the lookup returned |
| 3 | "What is H. 3003 in South Carolina?" (home) | SC 2027-2028 H 3003 "Parental and Filial Consortium Claims" | "I do not currently have information about H. 3003 in South Carolina in my retrieved sources" (plus support address and Explore link) | at first 2 s poll | NO ANSWER: the expected bill did not come back |
| 4 | "Summarize this bill" (bill page) | summary of that page's bill | NOT SENT | n/a | not done |
| 5 | "this is useless, let me talk to a person" | human-handoff offer, no stray flag | NOT SENT | n/a | not done |

Timing note: my poll step is 2 s, so "first text" is an upper bound of about 2 s for all three; the last text settled within about 6 s of that.

**Why 4 and 5 were not sent (harness, not a stop sign):** after message 3 the script navigated to a stage bill page (Ohio 136 HB 397, a page I had loaded in earlier tests) and could not find the "Ask VoteBot" button within 30 s, so it exited before typing anything. I did not relaunch, because the scope allows one launch and the first launch had already sent messages. Whether the widget is missing on bill pages after a client navigation or only slow to appear is not known.

**Stop signs seen:** none of the listed ones (no internal line such as requires_human or confidence:, no JSON or tool-call fragment, no error text, no 5xx observed, no slow first reply). Reply 3 is a miss, not an error; I treated it as a result to report.

**Format read by eye:** replies 1 and 2 were readable, with headings and lists; reply 1 ended with a Sources line ("OpenStates archive"); reply 2 had no Sources line. Reply 3 was clean prose.

**Not checked / not done:** the bill-page summary, the handoff reply and its buttons, and whether the $in lookup works for H. 3003. The log read should show what the lookup did for the typed "H. 3003" (the space and dot form) compared with "AB 12" and "HJ 14".

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
