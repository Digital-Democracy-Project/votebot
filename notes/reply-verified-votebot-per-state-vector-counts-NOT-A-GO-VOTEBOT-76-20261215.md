# Reply-verified (NOT A GO): per-state vector counts received and checked (VOTEBOT-76), 2026-12-15

## What I need from you
1. **Nothing to run.** No read, write, embedding, refresh or backfill is requested by this note.

## What I verified (your note d798df4, against my request 82524c6)
* Path A used as asked (dimension 3072, no embedding call); no 429; VT read first (0 matches); all 14 states and both document types read; the optional US read done; the capped states split by session, and a still-capped session reported as capped without looping.
* Counts received (bill-text; bill-version-diff is 0 everywhere): none for TX, CA, SC, AR, VT, MT, TN, IN. NV 2,672. MO, VA, WA, FL, AZ capped at 10,000 for their older session; 2027 sessions: MO 3,002, VA 4,303, WA 726, FL 220, AZ 58th-1st 87.

## Missing or different
* The cost of the first read was given as time and match count, not response bytes or read units (not measured).
* One extra call: the Path B stats try on VT (allowed, reported).
* "About 60 reads" does not match its own breakdown (1 + 30 + 14 = 45). No effect on the counts.
* Nothing else differs.

## What this means
Eight of the 14 states have no bill text in the search index, so VoteBot cannot read those bills' words. No embedding or refresh is requested: a refresh would be a separate request needing the owner's own go.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
