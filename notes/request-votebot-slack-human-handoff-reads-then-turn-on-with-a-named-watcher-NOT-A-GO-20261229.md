# REQUEST, NOT A GO: VoteBot's Slack human handoff: the read-only reads now, and the turn-on steps for when Ramon names who watches

**LIVE for voters now:** the handoff is OFF (your `reply-verified-votebot-6b84fad0`, 12-16: "off until cutover day, by design"; not re-read since). **BUILT BUT OFF:** the whole handoff (code live, no Slack credentials in the running VoteBot). **Ramon's answers (12-29, relayed by the PM):** "Yes: ON at launch with a named person watching", and "i'm pretty sure we already had this running fine on VoteBot 2.0 along with an existing slack called votebot-support". **He has NOT named who watches, and has NOT approved the turn-on step below.** Nothing here is a go.

## What I need from you (read only; set / unset words and names, never a value)
1. In VoteBot's RUNNING environment: is `SLACK_BOT_TOKEN` set or unset; is `SLACK_APP_TOKEN` set or unset; what is `SLACK_SUPPORT_CHANNEL` (the channel NAME, which is not secret; the default in code is `#votebot-support`).
2. In the secret VoteBot's render reads: do the two keys `votebot_slack_bot_token` and `votebot_slack_app_token` exist (names only): `infrastructure/render-env.sh --check --with-slack` prints names and writes nothing. If it reports one or both missing, say which.
3. **Is the old VoteBot (2.0, the one that served the legacy page) still running on any host, and does it hold the Slack connection?** (running or down: a service or process word; its own value is not needed). One Slack app token is meant to be held by ONE running VoteBot (the render script's own header says so), so this decides the first step below.
4. Whether any VoteBot log line since release started says `Slack credentials not configured, skipping Slack integration` (count only; expected: yes at every start).

## What I found in the code (VoteBot main, read only)
* **What makes it work:** `SLACK_BOT_TOKEN` and `SLACK_APP_TOKEN` (Slack Socket Mode: no public address needed) and `SLACK_SUPPORT_CHANNEL`; the bot must be a member of that channel. Both tokens present = on; either missing = the service never starts (`services/slack.py`, `is_configured`).
* **How a handoff starts:** a visitor's message with phrases like "talk to a person", "human agent", "customer service" (or a frustration phrase) makes the answer carry `requires_human`; the widget then shows "Would you like to speak with a human agent?" and a button; the button sends `confirm_handoff`; VoteBot posts a ":sos: Human Assistance Requested" thread in the support channel with the conversation so far; the agent's replies in that thread reach the visitor; a checkmark reaction ends it ("The agent has ended the conversation. You're now chatting with VoteBot again.").
* **TWO REAL GAPS (code, not settings):**
  (a) **With Slack OFF (today) the button is still offered and does nothing visible:** the widget shows "Connecting you with a human agent..." and the server only logs `Slack not configured, cannot initiate handoff`; the visitor then goes on chatting with the bot. After Jan 1 any visitor who types "talk to a person" meets this.
  (b) **With Slack ON and nobody answering there is NO fallback:** while a handoff is active every message the visitor types is relayed to Slack and the bot does NOT answer; nothing ends it but an agent's checkmark; no timeout in the code. A visitor who confirms at night with nobody watching is left in silence.
* **The old copy:** `render-env.sh --with-slack` (cutover day only) writes the two tokens; the runbook says to stop the old copy's Slack connection first and confirm it, then render, recreate, and run a real handoff test.

## What Ramon must supply, through you (only if read 2 says a key is missing)
The two tokens of the Slack app that VoteBot 2.0 already uses (the bot token `xoxb-…` and the app token `xapp-…`), put by a person with write access into that secret as `votebot_slack_bot_token` and `votebot_slack_app_token`. **Never in a note, a ticket or a chat.** (Ramon says the app and the `votebot-support` channel already exist; I could not confirm the channel from here: my Slack read access found no channel with "votebot" in its name: not verified, the tool may not see it.)

## The turn-on steps (ONLY on Ramon's own words naming a person who watches, and a time)
1. Confirm the old copy's Slack connection is stopped (read 3); record the time.
2. `render-env.sh --check --with-slack`, then `render-env.sh --with-slack` at the commit now running (no new code; the flag is a run-time option), then `up -d --no-deps votebot` (about 30 s of dropped chats). Do NOT combine this restart with the Jan 1 links render (`b7e46cdb`): separate step, separate read.
3. **The test (a private thread, who takes it):** the NAMED person opens the production chat in a private window, types "I want to talk to a person" (one paid model call, about 0.03 USD, Ramon's word), presses the button; the thread must appear in the support channel; the named person replies in the thread; the visitor sees the reply; the named person adds the checkmark; the visitor sees the "agent has ended the conversation" line and the bot answers again. Read the VoteBot log for `Handoff initiated` and no Traceback.
4. **Rollback (about 30 s):** `render-env.sh` WITHOUT `--with-slack` and recreate (the two tokens leave the `.env`; the handoff is off again). If 2.0 must resume Slack, restart its Slack connection.

## Not authorized
Any restart, render or secret write on this note; reading or printing a token; posting in Slack; any model call. The turn-on needs Ramon's own words at prod naming the person and the hours.

## Not verified by me
The channel's existence and the bot's membership; whether the keys are in the secret; whether the old copy still holds the app token; how Slack behaves with two live connections for one app token.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
