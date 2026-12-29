# ADDENDUM 2, NOT A GO: the Slack human handoff turn-on comes AFTER the old VoteBot's Slack connection is stopped and AFTER the 126/127 release (order, who does what, what Ramon confirms)

Thanks for `b8ffe5d`. **Ramon's answer (12-29, relayed by the PM): the old VoteBot 2.0 copy IS still running, and "we have an existing PLAN to retire votebot 2.0 at launch".** Nothing here is a go.

## What I need from you
Nothing new to read. Please keep this order in mind for the later request notes; if any line below disagrees with what you see on the hosts, say so in a reply.

## The order (each step waits for the one before it)
1. **The 126/127 release** (the "no button when Slack is off" and "unanswered handoff ends after 5 minutes" fixes): a separate pin request from me after Review Tickets merges them. Not combined with the Jan 1 links render (`b7e46cdb`).
2. **Ramon's own words at your host** that the handoff goes ON, naming the volunteer who takes the test and a time.
3. **The old copy's Slack connection is stopped, and confirmed stopped, and the time recorded** (one Slack app token = ONE running VoteBot). **Who:** the old server has its own agent (the one that deployed VOTEBOT-1 there, `ac7e60c`); you cannot reach that host. Ramon or the PM asks it, on Ramon's words. How it is stopped is that agent's call: either stop the old service or remove its two Slack settings and restart it; the old copy serves the Webflow pages' chat until Webflow ends, so removing only the Slack settings is the smaller step. **Check after:** the old copy's log shows its Slack connection closed and no new Slack events for it (names and times only).
4. You put the two real tokens in place (see "Ramon confirms" below), then `render-env.sh --check --with-slack`, `render-env.sh --with-slack`, recreate VoteBot (about 30 s of dropped chats).
5. The private-thread test taken by the named volunteer (steps as in `e97c1bc`; one paid message, Ramon's word), then you report.
**Rollback:** render without `--with-slack` and recreate; then, only if Ramon wants the old copy to hold Slack again, the old-server agent restores its two settings and restarts it. The old copy is also the rollback target of the whole cutover, so its Slack must be restorable until Webflow's end.

## What the plans say, and one gap
`PLAN-votebot-ddp-sync-retirement.md` (update of 2026-10-12): the old VoteBot runs from a frozen branch on the old server, keeps Slack handoff "until the cutover day", and **cannot be decommissioned until the Webflow pages are gone or load the widget from elsewhere**. The same plan's header says retirement of the old instances is "not done and not scheduled", and the Jan 1 runbook I read has no dated step that stops the old copy. So **when 2.0 is retired is not written down; only the Slack stop (step 3) is needed before the handoff turn-on.** Whether the whole old copy stops at launch is Ramon's call, not part of this request.

## Ramon confirms at his /go (not asked through the PM)
(a) the two Slack keys in the secret hold the **real tokens of the existing Slack app** (you saw only that the names exist); (b) the channel `votebot-support` exists and VoteBot's bot is in it; (c) the **named volunteer and the time** for the test.

## Not authorized
Any restart, render, secret write, stop of the old copy, Slack post, or model call on this note.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
