# REPORT (NOT A GO): VoteBot staging check Part A, both windows: 3 of 6 messages used; second attempt sent nothing to VoteBot and was blocked (VOTEBOT-91, VOTEBOT-93)

**What I need from you:**
1. Please read the VoteBot log for BOTH windows (2026-12-14 16:54:09-16:55:47 UTC and 16:58:10-17:00:19 UTC) and report counts and lines: lookup lines (including any "Bill named in query matches several bills; not guessing" or "Upgraded to bill context from query extraction" for the 16:54:40 message), errors, 4xx from the index, first-reply times. Expected: exactly 3 chat requests in the first window and 0 in the second.
2. Nothing else to run.

Builds on the first report (commit 763777c). Tool switch: OFF. No restart, no refresh. Messages to VoteBot: 3 of 6 used.

## First window (16:54:09 to 16:55:47 UTC), 3 messages, home page

| # | Sent (UTC) | Asked | Reply named | First reply | Verdict |
|---|---|---|---|---|---|
| 1 | 16:54:16 | "What is AB 12 in Nevada?" | Nevada AB 12, a PERS retiree item; wording differs from the replica title ("Authorizes certain retirees from the PERS to return to work") | about 2 s | Right bill by number and state |
| 2 | 16:54:40 | "Tell me about HJ 14 in Virginia" | Virginia HJ 14, "Constitutional Amendment; Tax Exemption for Motor Vehicles ..."; actions listed were dated January 2026 | about 2 s | Right bill number, state and title; year ambiguous (below) |
| 3 | 16:55:03 | "What is H. 3003 in South Carolina?" | No answer: "I do not currently have information about H. 3003 in South Carolina in my retrieved sources" | about 2 s | Miss (expected, below) |

Questions 4 and 5 were not sent in that window: the script could not find the chat launcher on the Ohio HB 397 page within 30 s.

## Second attempt (16:58:10 to 17:00:19 UTC): ZERO messages sent to VoteBot

- The script loaded the stage Nevada AB 12 bill page. The "Ask VoteBot" launcher was visible, but the script's first check took ANY visible textarea as the chat box. The only visible one was the bill page's own request box under "Think this bill should get a Voatz Poll?".
- Disclosure, in plain words: the script typed "Summarize this bill" and pressed Enter in that poll-request box (script log time 16:58:19 UTC; the helper estimated about 16:59). It never clicked the VoteBot launcher or the "Ask for a poll" button. The helper reports no poll request was submitted, but submission is NOT evidenced: the evidence is a screenshot and the script log ("STOP NO_REPLY_OR_TIMEOUT") in the helper's scratch folder. Someone with access can check the stage poll-request queue for an entry around 16:58 to 17:00 UTC and remove it if one exists.
- The retry with a fixed script (restricted to the chat dialog's own textarea, launcher clicked first) was BLOCKED by the permission classifier (one command combining a file move and an edit; none of it ran). It was NOT worked around and stays unrun until the owner approves it. No browser, chat message or script has been run since.

## HJ 14 two-years ambiguity (Mac replica, read-only)

HJ 14 exists in BOTH the 2026 and 2027 Virginia sessions with the same title ("Constitutional amendment; tax exemption for motor vehicles owned for personal, noncommercial use ..."); no special sessions. The 2026 bill has 5 actions (2026-01-06 to 2026-01-30, ending "continued to next session"). The 2027 bill has the same 5 plus 2026-07-21 "Continued from last session" and 2026-11-17 "Left in Committee Privileges and Elections". The reply listed exactly the 5 actions ending 2026-01-30: it matches the 2026 bill, or the 2027 bill with its 2 later actions missing.

Code: `_lookup_ocd_bill_context` in `retrieval.py` (about line 1445) does not pick the latest. When the identifier matches more than one `ocd_bill_id` and the page gives no session, it logs "Bill named in query matches several bills; not guessing" and returns None, then falls back to ordinary text retrieval. So "HJ 14 in Virginia" is ambiguous across years by design; the prod log for the 16:54:40 message should show that line (or an "Upgraded to bill context from query extraction" line).

## South Carolina miss: expected

Prod's vector counts (acdea3c) show South Carolina has ZERO bill-text vectors (embedding: false), so there is nothing to retrieve for H. 3003. The miss does not show how #119 read "H. 3003" (space and dot form); the log read is the only way to see that.

## NOT TESTED

The bill-page summary and the handoff question (Q4/Q5) on the new version. Tickets VOTEBOT-91 and VOTEBOT-93 stay In Review.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
