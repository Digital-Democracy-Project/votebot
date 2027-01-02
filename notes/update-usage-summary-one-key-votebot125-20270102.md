# NOT A GO: update: the usage-summary route will need ONE secret once PR 154 is released

**What I need from you:** nothing; this is information.

Written 2027-01-02 (VOTEBOT-125).

What changed: the owner decided the usage-summary route should need one secret, not two. Pull request 154 (head 845e66bb) makes the second value (the salt) optional: when it is not set, it is derived from the token. That pull request is in review. It is NOT merged and NOT released.

What stays true for now:
- My earlier request, commit 3240f23 on this branch, lists a token and a salt. It stands for the CURRENT build, because the deployed build does not contain PR 154 and still needs both values if the route is ever turned on.
- The route stays off. Nothing is asked of the prod agent now, and no go is given here.
- A later release note will say when the salt becomes optional. Until that note, treat two secrets as required.
