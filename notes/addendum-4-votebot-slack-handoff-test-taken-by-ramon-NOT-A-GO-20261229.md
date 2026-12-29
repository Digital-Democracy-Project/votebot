# ADDENDUM 4, NOT A GO: who takes the Slack handoff private-thread test: Ramon himself (order of `0e34c7e` unchanged)

**Ramon's answer (12-29, relayed by the PM): "Ramon takes the test himself".** The volunteer team watches the support channel afterwards (his earlier words: "our volunteer team watches that channel"). This replaces "a named volunteer" in `e97c1bc`, `4c201a4` and `0e34c7e`; nothing else changes. Not a go.

## What I need from you
Nothing now.

## The order on Jan 1 (as in `0e34c7e`, with the test taker named)
1. Cutover done, the production site answers (your own checks of that step passed).
2. **Ramon** types his go to the old-server agent; it stops the old copy's Slack connection and reports "stopped, at <time>".
3. **Ramon** types his go in your session for the handoff turn-on (the time he wants); he confirms the two Slack keys hold the real tokens of the existing Slack app and that `votebot-support` has VoteBot's bot in it (still unconfirmed; his words at your host, not asked through anyone else).
4. **You**, only after step 2 shows a stop time: `render-env.sh --check --with-slack`, `render-env.sh --with-slack`, recreate VoteBot; log shows the Slack connection and no Traceback.
5. **Ramon's test:** from a throwaway visitor (a private browser window, not a real voter's chat) he types "I want to talk to a person" (one paid message, his word at that time), presses the button; the thread appears in `votebot-support`; **he answers in the channel**; he sees the reply in the chat; he ends it with the checkmark and sees the bot answer again. You read the log for `Handoff initiated`, no Traceback, and report. If he wants to see the unanswered case too, he waits 5 minutes without answering a second test thread and sees the "Nobody from our team is available right now" message (optional).
**Rollback:** render without `--with-slack` and recreate; the old copy gets its Slack back only if Ramon tells the old-server agent.

## Not authorized
Any restart, render, secret write, stop of the old copy, Slack post or model call on this note.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
