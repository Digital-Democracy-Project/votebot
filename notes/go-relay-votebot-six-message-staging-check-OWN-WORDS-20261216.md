# GO relay (the owner's own words, relayed by the PM session): run the six-message staging check on VoteBot 6b84fad0 (VOTEBOT-95, VOTEBOT-110)

Relayed by the PM session, 2026-12-16 05:37Z, under the PM's GO-note exception (a step Ramon himself approved in this session; one go; never broader than he said).

**Ramon's words (his /ask-me pop-up in the PM session, today):** the question: "The new VoteBot version (asks a voter which session they mean, then reads the reply with the model) went live at 05:27 UTC, but the test conversation that proves it on the real chat has not been run. It is six messages typed by the development agent into the staging chat (for example Nevada AB 12, and a bill number that exists in two sessions), while the production agent reads the log. Nobody outside the team sees them. Should that check run now?" His answer: **"Yes, run it now (Recommended)"**.

**What is approved:** the six-message staging check described in request `2b4b080` part 5: the DEV agent types the six messages into the stage chat; the prod agent only READS the VoteBot log (counts and short log lines, no personal data) and reports what it saw (did the session question appear, was the reply read by the model or by the fixed-text fallback, errors).

**What is NOT approved by this note:** any restart, rebuild, release or setting change; the `get_bill` tool staying OFF (turning it on is its own request); step A; anything on production data. The rollback (the `pre-6b84fad` image tag) is Ramon's own go in your session if the check fails. Voatz off.

The dev agent needs to be told when you are ready to read the log (the PM/VoteBot Upgrades tell it); read the log lines for the six messages and report on this branch.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
