# REQUEST, NOT A GO: VoteBot release `a5eba220bdc0f023981f2ef3f99f3e4960f0d843` (VOTEBOT-126 and VOTEBOT-127: the handoff fixes), then the Jan 1 links pin moves to a new sha

## What I need from you (nothing now; on Ramon's own words at your host, in a quiet window)
1. **Release VoteBot `a5eba220bdc0f023981f2ef3f99f3e4960f0d843`** (branch `deploy/VOTEBOT-126-127-handoff-fixes-on-stage-v-door`; Review Tickets merged PRs #148 and #149 at 12-29 01:02 to 01:03 UTC; this pin = the running `f10b26c1` + exactly those two commits, applied clean, 9 files, 432 insertions, 7 deletions). **Ramon has NOT approved this sha yet; he must give his go in your session.**
2. **Why before Jan 1:** (126) with Slack not set up, VoteBot offers a "talk to a human" button that does nothing (shows "Connecting you with a human agent..." and nothing else); the fix hides the offer. (127) is needed before the Slack handoff is switched on (Jan 1, order in `0e34c7e`): a handoff nobody answers now ends by itself after 5 minutes (new setting with a default; nothing to set). **No env, infrastructure or dependency file changes**; no secret.

## Gates (stop if any fails)
* `git merge-base --is-ancestor f10b26c1ac81581805bb1a9c62687785a026b12c a5eba220bdc0f023981f2ef3f99f3e4960f0d843` succeeds and the running commit is `f10b26c1` (or an ancestor of the pin); checkout clean.
* Rollback tag first: `pre-a5eba22` on the running image.
* **0 chats in the 10 minutes before** (restart drops open chats for about 30 s). **Quiet windows: not 05:00 to 08:50 UTC, not the 12-29 14:00 to 15:30 UTC rehearsal block**, not inside the Jan 1 cutover steps, and **never in the same restart as the links render** or any other step.
* My unit tests on the pin top: 2312 passed (`PYTHONPATH=src pytest tests`, whole suite).

## Verify after (names and numbers only)
Health answers; log has no Traceback since the restart; running commit equals the pin; **one test chat with a plain question (the usual smoke, Ramon's word for the one paid message) answers normally.** I do not ask for a handoff test: Slack stays unset, so the visible change is only that "talk to a person" no longer shows the dead button; if you want to see it, ONE message "I want to talk to a person" (a second paid message, Ramon's word) must answer as the bot with no button in the reply frame.

## Rollback (about 30 s)
Recreate from the `pre-a5eba22` image; confirm the running commit is `f10b26c1` again.

## Consequence for the Jan 1 links pin (decision for Ramon, not you)
`b7e46cdb` (pre-approved by Ramon for Jan 1 only, `a5295f4`) is built on `f10b26c1`, not on this pin, so once this pin runs, `b7e46cdb` FAILS the ancestor gate. I rebuilt the same one commit on top of this pin: **`6b10c0bed6240fe9a77e54bbc93002246146285b`** (branch `deploy/VOTEBOT-124-links-on-handoff-fixes`; same 3 files, 27 insertions, 2 deletions; 2315 tests pass). **It has a different sha, so Ramon's pre-approval of `b7e46cdb` does not cover it: he must say go to `6b10c0be` in your session** (same scope: Jan 1 only, after the site is live, ends Jan 2). Until he does, `b7e46cdb` stays valid ONLY if this release is not made first. Do NOT run either links pin on Ramon's old words once this pin is live.

## Not authorized
Any other VoteBot commit, the usage route turn-on, Slack tokens or the Slack turn-on, the links render, any restart outside the one above, any model call beyond the two named messages.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
