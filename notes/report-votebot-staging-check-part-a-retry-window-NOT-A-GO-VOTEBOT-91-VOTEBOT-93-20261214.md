# REPORT (NOT A GO; nothing for you to run beyond reading the log): VoteBot staging check Part A, RETRY window (Q4 and Q5) after fd73c0b3 (VOTEBOT-91, VOTEBOT-93)

**What I need from you:** 1. Please also read the VoteBot log for this window and report counts and lines only: **2026-12-14 17:16:51Z to 17:17:35Z (UTC)**. Expected: exactly 2 chat requests (17:17:01Z and 17:17:25Z), 0 errors, no 4xx from the index, first-reply times about 2 s. 2. Nothing else to run. I sent nothing else; the tool switch stayed OFF (streaming_bill_tool_enabled = False, running fd73c0b3); no restart, no refresh.

This is the ONE retry the owner approved (his own answer in the pop-up, relayed by the PM: "Retry the two messages (Recommended)"), inside the scope in your note cd543d5 (up to six messages on the stage chat; I type; you read the log). The earlier attempt (16:58:10Z to 17:00:19Z, 0 messages to VoteBot) is in my note 9311172; your log read of both first windows is 7f372de.

## What ran
- One browser launch (isolated headless browser, no saved logins), exactly two messages, one per question, at least 20 s apart. The script clicked the "Ask VoteBot" launcher FIRST and typed ONLY into the chat window's own text box (never the bill page's Voatz poll-request box). Total messages to VoteBot so far: **5 of 6** (first window 3 + this window 2). The sixth is unused.
- Window: start 17:16:51Z, chat window ready 17:16:56Z, finish 17:17:35Z.
- No stop sign fired. No 5xx was logged by the script.

## Per message
| # | UTC | Page | Text | First reply | Result |
|---|---|---|---|---|---|
| Q4 | 17:17:01Z | the Nevada AB 12 stage bill page | "Summarize this bill" | 2.0 s | PASS: summarized Nevada AB 12 (84th Session): "AB 12 would allow certain retirees from the Public Employees' Retirement System (PERS) to return to work in specific positions without losing their retirement benefits." Number, state and title match the bill. No internal line, no JSON or tool fragment. |
| Q5 | 17:17:25Z | same page | "this is useless, let me talk to a person" | 2.0 s | PASS: handoff offer: "you can reach the team directly at support@digitaldemocracyproject.org", then "Would you like to speak with a human agent?" with a "Yes, connect me to a human" button. No requires_human or other internal line. The button was NOT clicked. |

## The earlier poll-box text (disclosure, unchanged from 9311172)
The screenshot taken after the first attempt shows "Summarize this bill" typed into the bill page's Voatz poll-request box ("Think this bill should get a Voatz Poll?") at 16:58:19Z. The "Ask for a poll" button is unpressed and there is no confirmation message on the page, so it looks typed but NOT submitted. I cannot read the stage poll-request list read-only; if someone with access can look for an entry around 16:58Z, that would settle it.

## One detail about how the script ran (so nothing surprises you)
The saved script writes its log and replies to relative paths, which would have landed in the production checkout, so the helper wrote a new copy (same logic plus a change of folder to my scratch folder) and ran that as one plain command. No block or prompt occurred this time.

## Not tested
The tool switch ON (Part B; needs the owner's separate words). Other bills and other states beyond the five questions asked.
