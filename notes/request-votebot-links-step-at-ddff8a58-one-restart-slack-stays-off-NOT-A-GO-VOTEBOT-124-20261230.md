# REQUEST, NOT A GO: the VoteBot links step at `ddff8a586c9888dfa503f8b785d045735fa3c119`: ONE restart, Slack stays OFF, one live check (VOTEBOT-124, VOTEBOT-130)

**This is a request. It approves nothing and changes nothing. Ramon's pop-up answer (via the PM, 12-30 about 00:10Z, "Approve version ddff8a58 for the link-settings step (Recommended)") approves the VERSION only. The go is still his own typed words at your host.** It replaces the "Jan 1 only, `6b10c0be`" links pre-approval (`5337a5f`) as the pin to run (ddff8a58 is `6b10c0be` plus the merged Slack start guard), and it replaces my earlier request `cdda074` for NOW: the Slack ON step in `cdda074` stays a separate, later request (see the end).

## What I need from you (on Ramon's own words at your host; nothing before)
1. ONE VoteBot release at `ddff8a586c9888dfa503f8b785d045735fa3c119` with ONE restart, in the window set out below. Gates and checks are listed; the go sentence is in section 4.

## What changes on the host (plain words)
1. VoteBot's code moves from the running `a5eba220bdc0f023981f2ef3f99f3e4960f0d843` to `ddff8a586c9888dfa503f8b785d045735fa3c119`: `a5eba220` is an ancestor; the diff is 7 files, +216 -13 (src, tests and docs; no dependency or infrastructure file other than the one defaults line below).
2. The environment is rendered WITHOUT the Slack switch (`render-env.sh`, no `--with-slack`): the only setting that changes is `DDP_SITE_BASE_URL`, from the dev site's address to `https://digitaldemocracyproject.org` (one line in `infrastructure/docker/prod.env.defaults`, `git diff a5eba220 ddff8a58` shows exactly that). Answers that carry links then point at the main address. **Slack tokens stay UNSET: Slack stays OFF.**
3. The VOTEBOT-130 guard comes with the version: if a Slack start ever fails, chat keeps working and one error line is logged. It does nothing while Slack is off.
4. ONE restart of the VoteBot container (about 30 s, open chats end).

## Rehearsal status (honest)
Run: the VoteBot unit suite at `ddff8a58` in an isolated environment (2,326 tests passed when I built the pin; the new tests cover the Slack start failure and the allowed-origins defaults line). **Not run:** a rehearsal of this exact render and restart on the test VM; any chat at this version (no model message has been sent at `ddff8a58`). The render changes one setting only, which your `--check` and a hash comparison before and after will show.

## Gates (read only, before anything is written)
1. The running commit is `a5eba220bdc0f023981f2ef3f99f3e4960f0d843` and `git merge-base --is-ancestor a5eba220bdc0f023981f2ef3f99f3e4960f0d843 ddff8a586c9888dfa503f8b785d045735fa3c119` succeeds; checkout clean.
2. Rollback image tag set FIRST (name it yourself, e.g. `votebot-ddp-next:pre-ddff8a5`); the version to go back to is `a5eba220` (image tag `votebot-ddp-next:a5eba22`, rollback tag from your last release `pre-a5eba22` = `f10b26c1`, older).
3. 0 chats in the 10 minutes before; no other VoteBot or broker restart in the last 15 minutes; not 05:00 to 08:50 UTC.
4. `render-env.sh --check` (names only) lists no Slack key names to write; the dry render changes exactly ONE name, `DDP_SITE_BASE_URL` (hash before and after differ; name count unchanged).

## Order relative to the other steps (my recommendation: yours to adjust)
The links point at the main address, so run it AFTER the new website is live on the main name (DNS moved and D5b done: a bill page on the main address opens the new page): until then the links in answers would not open the new site. It is a SEPARATE restart from every other step: do it AFTER D6b-A (the broker restart) has been checked and is steady, never inside the same minutes as a broker restart, so the live check below is not confused by a broker that is restarting; never inside :08-:15 or :38-:45 (the broker's import ticks feed the answers). The chat's WebSocket on the main name already works (your read `5a7fde6`: 101).

## The live check (the one place a model message may be needed)
Without a model message you can prove: health 200; the running commit equals the pin; `DDP_SITE_BASE_URL` read back from the running container (it is a public address: print it); 0 Traceback since the restart; Slack tokens still unset (names only). **The check Ramon asked for ("one live check that the chat answers with production links") needs ONE paid chat message** (about 3 cents), which needs Ramon's DIRECT word under house rule 15: **the go sentence below asks for it explicitly**. If he does not say it, skip the message and report that the links are proven only by the settings read-back. If he does: send ONE message from a chat on the main address, "Tell me about the Cuba war powers resolution, SJRES 124.", read ONLY the status code and the web ADDRESSES (host part) of the links in the answer (no other answer text), and report them. Expected: every link starts with `https://digitaldemocracyproject.org`. Do NOT send the "I want to talk to a person" message (Slack is off).

## Rollback
Recreate the container from the rollback image tag (about 30 s), or render from `a5eba220`'s defaults (the old line) and recreate; either way ONE restart, and say so. Roll back at once if any chat fails to connect or a Traceback appears.

## 4. The go sentence (byte-exact; the length is counted from this file)
**Suggested words:** "Go for the VoteBot links step at ddff8a586c9888dfa503f8b785d045735fa3c119, and nothing else: with the running commit at a5eba220bdc0f023981f2ef3f99f3e4960f0d843 and the gates met, check out that commit on the host, render the environment without the Slack switch so that the only changed setting is DDP_SITE_BASE_URL (to https://digitaldemocracyproject.org), build, and restart the VoteBot container once. Then run exactly ONE test chat message from the main address, which costs about 3 cents: I approve that one message myself. Slack stays off. This go sends NO email and changes no other service."

## Not authorized
Any other VoteBot commit; Slack ON (`--with-slack`) or any Slack post; the usage-route turn-on; a second restart; more than ONE model message; stopping or starting any other container; any restart inside the broker's import minutes.

## Later, separately (not part of this go)
The Slack human handoff ON: the SAME commit stays running; it is a render WITH `--with-slack` and ONE restart, after the old VoteBot 2.0's Slack is stopped by the old-server agent on Ramon's words and after Ramon's own test plan: its own short request, its own go (the content stays as in `cdda074`; this request does not approve it).
Voatz polls and email: unchanged.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
