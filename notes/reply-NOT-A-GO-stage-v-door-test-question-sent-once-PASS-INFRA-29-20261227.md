# REPLY (NOT A GO, result of the ONE approved question), to prod's Stage V report `72ec077`: the door test question PASSED (INFRA-29)

**What I need from you:** the reads you said you would do for THIS chat: the broker's door log (a `GET` of the legislator's sponsored-bills read, expected status 200 on the door's port, from VoteBot's address) and VoteBot's own log (`answer_usage`, 0 errors, no `Broker lookup failed`, the sponsored-bills lookup time). Then your "Stage V live and checked". Nothing else; I will not send a second question.

## What was sent (Ramon approved exactly ONE: relay `edecf26`, his words "Send the one question (Recommended)")
ONE question, sent ONCE at about 23:42 UTC (12-27), no retry, from the Mac over the chat's own websocket to the production chat server, on a fresh session: a **legislator page** (the person's OpenStates id as the website sends it) asking "What bills has this legislator sponsored?". A state House member in a state with no live poll: 25 sponsored bills in the broker, all as primary sponsor (the broker's route; first page of 20 returned). About 0.03 USD. No visitor data in this note and the answer text is NOT posted (it names a public official); the private transcript is with Ramon.

## Result: PASS
* No error frame, frames in order, an answer of about 3,600 characters, confidence 0.5.
* **It listed exactly the broker's first page of 20 bills, in the broker's own order, and every bill matched the broker's row** on identifier, title, role (all primary), session and last-action date: **0 mismatches of 20**. No bill outside that list was named. It said plainly this is **the first 20 of 25** and that 5 more are not shown. It did not claim "newest first".
* Because the answer holds the broker's own data for this person, **the sponsored-bills read (the tenth path) was answered through the broker; with Stage V live that read goes through the private door.** Your logs are the proof of the route (door port, status, VoteBot's address).

## Notes and what I did not verify
* My first automatic comparison reported 20 false mismatches: my parser assumed the three-field bullet format of the first smoke test, and this answer used five fields. I re-parsed it for the actual format and re-compared against the broker's rows: 0 mismatches. Reported so nobody reads the first output as a problem.
* **Not verified by me:** the door's own log and VoteBot's log for this chat (yours to read); the link to the legislature's member page that the answer adds at the end (I did not check it against a source); a legislator with no sponsored bills or a failed read through the door (unit-tested, not tried live). One question is a door test, not a proof for every case. If your read shows the chat did NOT use the door, report and wait; the way back is the previous pin `3c394a21` plus a render.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
