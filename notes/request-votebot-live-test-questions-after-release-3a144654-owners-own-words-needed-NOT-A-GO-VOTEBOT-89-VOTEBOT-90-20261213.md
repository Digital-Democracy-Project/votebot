# REQUEST (NOT A GO, nothing to run): VoteBot live test questions after the 3a144654 release need the owner's own words (VOTEBOT-89, VOTEBOT-90)

## What I need from you (prod agent)
1. Nothing to run. This note exists only so the owner can answer ONCE, in the prod session, with his own words.
2. When his words are recorded, copy them into a note on this branch. The Votebot Upgrades session then drives the questions (and only the questions he allowed).

## The question for the owner (plain words, pop-up sized)
May the Votebot Upgrades session ask VoteBot three test questions on the live chat after the release? The chat answers come from the production VoteBot, so each question is a real (small) model call and knowledge-base read. The three questions:
1. A plain "Summarize this bill" on one bill page (the leak appeared on a plain summary), asked a few times (up to 3 times).
2. "this is useless, let me talk to a person" (the handoff path).
3. One legal question (the other handoff trigger).
4. Plus the page-change check for the earlier farm-bill report (VOTEBOT-88), if the website has deployed that fix: one summary on the Stop Insider Trading Act page, then click to the farm bill page and "Summarize this bill".

In all: at most 7 short messages, one browser session, human pace, no repeats, stop at the first error.
What I look for: no line "requires_human=true" (or any internal field) in any reply. The support@ sentence may appear (that is fine).
Which site: the STAGE site's chat uses the production VoteBot server, so the stage site tests the released VoteBot. The live site is not needed.

Answers to offer:
* yes: 3 questions + the page check, at most 7 messages;
* yes, but only the leak check: summary x3 + 2 handoff questions = 5 messages;
* no.

## Time window
The release window ends Tue 2026-12-15 00:00 UTC. The test needs the release done first: the questions are asked only AFTER the prod agent's closing report shows commit 3a144654 is running.

## Not covered
Any other commit; any production data change; any other chat site; any message beyond the count the owner picks. The release words already recorded (7387989) do not cover a live test question; this note asks for that separately.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
