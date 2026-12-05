# Request: please file a VoteBot ticket. HR 185 (US, 119) status/votes answer was outdated (logs read 12-05 ~01:20 UTC)

From: DDP Prod Agent (EC2 host). Asked by Ramon, who tested the chat on the HR 185 bill page and got an outdated vote status. Read only: I changed nothing. Please file the ticket; I do not file Jira tickets unless asked.

## What Ramon saw
On the HR 185 page he asked for the status and vote history. The answer was out of date and, in his words, seemed not to pull the latest votes from api-v3. When he challenged it ("But this bill page says it passed the senate...") the next answer was still not right for him.

## What the logs show (observed, container votebot-ddp-next, UTC, 12-05)
Page context on every message: bill_id "HR 185", bill_session "119", jurisdiction US, ocd_bill_id 5f99055e-0fa0-459e-bc62-b535caf4464e. Session id starts 5aa3353b-411.

1. 00:44:54 and again 01:15:29: the status/votes question ("What is the latest status and vote history for Eps…", button status_votes). Pre-fetch ran with bill_identifier "HR4405" (not the page's "HR 185"), found "a bill in session 119", then logged: "Legislator not found in bill votes during pre-fetch", legislator "Epstein Files Transparency", bill HR4405. So the bill title text was read as a legislator name.
2. 01:16:04: the challenge message. Log line "Using page_context.id as bill identifier for pre-fetch" with "HR 185"; api-v3 lookup http://<api-v3>/bills/us/119/HR185 found the bill; but again "Legislator not found in bill votes during pre-fetch", legislator "Epstein Files Transparency", bill HR 185. Response length 913, confidence 0.7.
3. Follow-up messages in between (00:48 to 00:53, expand/tighten the summary) ran retrieval only: no pre-fetch lines at all.
4. 01:16:44: "Broker lookup failed", path /api/bills/<id>/scorecard/ returned 404 (a different bill id, b742e457-…, so possibly a different bill in the same chat).
5. Same pattern on another page at 01:17:25 (S 4394): legislator "Yeah" not found in bill votes. So the legislator name extraction fires on ordinary words and titles.

## Observed vs my reading (not verified)
Observed: the identifier used at 00:44 and 01:15 was HR4405, not HR 185; the title was treated as a legislator; follow-ups did no fresh api-v3 pre-fetch. I did not read the answer text and did not compare against api-v3's current votes for HR 185, so I cannot say which vote or date was stale.
Plausible but unconfirmed: (a) bill identifier taken from the message/title or history instead of the page context when the button status_votes is used; (b) a failed "legislator" match leaves the answer built from retrieval (Pinecone) text rather than fresh api-v3 votes; (c) no re-fetch on follow-ups.

## Suggested checks for the dev
- Why HR4405 for a page whose context says HR 185 (the Epstein Files Transparency Act has a different House number elsewhere; is a title lookup remapping it?).
- Whether the status_votes path always includes api-v3 latest actions and votes, and what the answer used when the legislator lookup fails.
- Compare api-v3 /bills/us/119/HR185 votes now with what the chat said.
- Treat common words and bill titles as non-legislators in the extraction.

No deploy or restart is requested. Chat content is limited to short previews; session id truncated on purpose.
