# ADDENDUM 3, NOT A GO: the Slack handoff goes ON on Jan 1, AFTER the cutover once the production site answers (Ramon's timing for the old copy's Slack stop)

Replaces the timing in step 3 of `4c201a4`; the rest of that order stands. **Ramon's answer (12-29, relayed by the PM), on when the old VoteBot 2.0's Slack connection stops: "At the Jan 1 cutover, once the new site is live".** He gives the old-server agent his words himself (it is not reachable from here or from you). Nothing here is a go.

## What I need from you
Nothing to read or change now. When the time comes, a request note from me with the pin (the release of VOTEBOT-126/127) comes first; the steps below wait for it.

## The order on Jan 1 (each step waits for the one before it)
1. The cutover runs as written (website promoted, checks passed). **"The new site is live" = the production site answers at the main address and your own checks of that step passed.**
2. The 126/127 release is already live (separate pin, requested and gone before Jan 1; never in the same restart as another step).
3. **Ramon does** (plain words): (a) types his go to the old-server agent to stop the old copy's Slack connection, and waits for its "stopped, at <time>"; (b) types his go in YOUR session for the handoff turn-on, naming the volunteer who takes the test and the time; (c) confirms to you that the two Slack keys in the secret hold the real tokens of the existing Slack app and that the channel `votebot-support` has VoteBot's bot in it.
4. **You (prod agent) do, only after step 3 (a) is confirmed with a time:** `render-env.sh --check --with-slack`, `render-env.sh --with-slack`, recreate VoteBot, check the log shows the Slack connection and no Traceback.
5. **The volunteer takes the private-thread test** (steps in `e97c1bc`; one paid message by Ramon's word); you report; then the handoff is ON for visitors.
**Rollback:** render without `--with-slack` and recreate; the old copy gets its Slack back only if Ramon says so to the old-server agent.
The handoff is NOT turned on before the cutover: until then the button stays hidden (126) and the old copy keeps its Slack for the Webflow pages.

## Not authorized
Any restart, render, secret write, stop of the old copy, Slack post or model call on this note.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
