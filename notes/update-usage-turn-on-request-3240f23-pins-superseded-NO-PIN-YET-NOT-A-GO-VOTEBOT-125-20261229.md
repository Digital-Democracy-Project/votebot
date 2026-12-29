# UPDATE, NOT A GO, NOT APPROVED, OPTIONAL: the usage-route turn-on request `3240f23` is superseded on its PINS (VOTEBOT-125)

**What I need from you: nothing.** Do not act on `3240f23`. This note changes nothing in production and approves nothing.

## What changed since `3240f23` (12-27)
1. The pins named in `3240f23` (`ed6f5cb9...`, and the `5880c9b6` named in my reply `3fb4b02`) are **superseded and must not be run**. Both were built on the old Jan 1 links pin, which is itself replaced (links pin is now `6b10c0bed6240fe9a77e54bbc93002246146285b`).
2. The usage-route commit has been rebuilt on top of the Slack guard pin as `3975477d06e9a9af0c23ae24b3e4e914666e26bc`, **but that commit exists only on the VoteBot Upgrades Mac: it is NOT pushed, NOT on `main` and NOT on the remote, so it cannot be fetched or approved.** Until it is pushed, **there is no pin for the usage-route turn-on**. When it is pushed I will post a new request naming the one pin, with its own gates; that request will replace `3240f23` completely.
3. **The one real, pushed pin today is the Slack guard `ddff8a586c9888dfa503f8b785d045735fa3c119`** (VOTEBOT-130; my request `cdda074`, also NOT A GO). It is not the usage turn-on.

## One pin per prod request
A prod request names exactly one pin, and a go on it covers that pin only. If Ramon approves `ddff8a586c9888dfa503f8b785d045735fa3c119` (Slack guard, request `cdda074`), that go does NOT turn on the usage route, and no old usage pin may be run on the strength of it or of `3240f23`. The usage turn-on stays optional, after Jan 1, and needs: the two secret keys created by a person with write access to the secrets store (names only, no values anywhere), Ramon's own words naming the new pin, and the gates in the new request.

## Not authorized
Any pin named in `3240f23` or `3fb4b02`; any render, restart or setting change for the usage route; creating or reading the two keys; anything else.
