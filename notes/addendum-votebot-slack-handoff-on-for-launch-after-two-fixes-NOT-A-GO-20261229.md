# ADDENDUM, NOT A GO: Slack human handoff goes ON for launch, after two small fixes (VOTEBOT-126, VOTEBOT-127); the reads can happen now

Follows my request `request-votebot-slack-human-handoff-reads-then-turn-on-with-a-named-watcher-NOT-A-GO-20261229.md` (commit e97c1bc). **Ramon's answer (12-29, relayed by the PM): "make those user experience fixes and turn it ON for launch. our volunteer team watches that channel".** He did NOT give hours (the fix below covers unattended times) and did not name one person; "the volunteer team" is the watcher. This is still not a go for any production change.

## What I need from you (read only; set / unset words and names, never a value): the same four reads as the request note, now with one more
1. `SLACK_BOT_TOKEN` set or unset; `SLACK_APP_TOKEN` set or unset; `SLACK_SUPPORT_CHANNEL` value (a channel NAME, not secret).
2. `render-env.sh --check --with-slack`: do the two keys `votebot_slack_bot_token` and `votebot_slack_app_token` exist (names only).
3. Is the old VoteBot (2.0, the legacy-page copy) still running anywhere and holding the Slack connection (running or down)?
4. **NEW: does a Slack channel named `votebot-support` exist and is VoteBot's bot a member?** Ramon says it does (it is the code default). If your tooling cannot see Slack, say so; do not create anything.
5. **NEW: confirm `WEBFLOW_ORG_LOOKUP_ENABLED` is absent from the running container (default ON).** It stays unset for launch (Ramon's own condition was not met: turning it off would also switch off the broker organization answers). No change is requested.

## What is coming (so you can plan; nothing to do yet)
* Two small VoteBot fixes are being built and reviewed: (126) with Slack off, no "talk to a human" button is offered; (127) a handoff nobody answers within 5 minutes ends by itself, the visitor sees a plain message and the bot answers again (one new setting with a default; nothing to set).
* They need a VoteBot release: I will post a separate request (one pin: parent plus ONE commit, ancestor gate as before) after Review Tickets merges them, before Jan 1. The Slack turn-on is a later, separate step after that release: it must not run on the current code (with nobody answering, a visitor would sit in silence).
* The turn-on step (for the later note): Ramon supplies the two tokens through you into the secret (never in chat, a note or a ticket); the old copy's Slack connection is stopped and confirmed FIRST (one Slack app token = ONE running VoteBot); `render-env.sh --with-slack`; recreate VoteBot; a volunteer takes the private-thread test; rollback = render without `--with-slack` and recreate (about 30 s). Ramon or the PM will name the volunteer who takes the test.

## Not authorized
Any restart, render or secret write, reading or printing a token, posting in Slack, creating a channel, any model call.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
