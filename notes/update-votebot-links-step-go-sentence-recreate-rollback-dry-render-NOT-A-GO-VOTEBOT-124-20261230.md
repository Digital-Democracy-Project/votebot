# UPDATE, NOT A GO: the VoteBot links step `60b1d1c`: new go sentence (recreate with `up -d`, rollback inside it) and a dry-render gate that works (VOTEBOT-124)

**This approves nothing and changes nothing. It REPLACES the go sentence and gate 4 of my request `60b1d1c`; everything else in `60b1d1c` stands (version `ddff8a586c9888dfa503f8b785d045735fa3c119`, Slack stays off, the order, the one test message). The sentence in `60b1d1c` must not be used: Ramon's own words at your host are for THIS one.** Found by Broker Assistant's review of `60b1d1c`; I checked each point against VoteBot `main`.

## What was wrong in `60b1d1c` (all three verified)
1. **"restart" is the wrong verb.** The compose file runs the image `votebot-ddp-next:local` and reads the env file at container creation: a plain `docker compose restart` keeps the old env file and the old image. The step is `docker compose ... up -d` (a recreate), as the VoteBot runbook says (`docs/RUNBOOK-civic-host-ddp-next.md`: "render ... then `up -d` to apply").
2. **The rollback was not inside the sentence.** The note said "roll back at once" but the sentence allowed ONE restart and named no rollback. The sentence below carries it. Because compose references `votebot-ddp-next:local`, the rollback image must be retagged to `:local`, and the old env line must be put back (the env file is rewritten whole by the render).
3. **Gate 4 cannot use `--check`.** `render-env.sh --check` prints names only and writes nothing, so it cannot show which VALUE changes. Use `--out FILE` (the script supports it, writes mode 600, atomic).

## Gate 4, replaced
Render to a private temp file with `render-env.sh --out <temp file outside the repo>` (no `--with-slack`); compare it to the current env file name by name using a HASH of each value (never print a value: secrets are in the file); expect exactly ONE name to differ, `DDP_SITE_BASE_URL`, and the same set of names otherwise (no Slack names); then DELETE the temp file. Also save the current env file as a private copy (mode 600) and tag the running image `votebot-ddp-next:pre-ddff8a5` BEFORE the render (rollback material).

## The go sentence (byte-exact; the length is counted from this file)
**Suggested words:** "Go for the VoteBot links step at ddff8a586c9888dfa503f8b785d045735fa3c119, and nothing else: with the running commit at a5eba220bdc0f023981f2ef3f99f3e4960f0d843 and the gates met, tag the running image votebot-ddp-next:pre-ddff8a5 and save the env file as a private copy, check out that commit on the host, render the environment without the Slack switch so that the only changed setting is DDP_SITE_BASE_URL (to https://digitaldemocracyproject.org), build the image (the compose file tags it votebot-ddp-next:local), and recreate the VoteBot container once with docker compose up -d. If any chat fails to connect or a Traceback appears, roll back at once: tag votebot-ddp-next:pre-ddff8a5 as votebot-ddp-next:local, put the saved env file back, and recreate once more with up -d. Then run exactly ONE test chat message from the main address, which costs about 3 cents: I approve that one message myself. Slack stays off. This go sends NO email and changes no other service."

## Unchanged from `60b1d1c`
Version, order (after the new site is live on the main name and after D6b-A is steady; never in the broker's restart minutes), the live check (one message; read only the status and the link addresses), "Slack ON stays a separate later request", not authorized list.
Voatz polls and email: unchanged.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
