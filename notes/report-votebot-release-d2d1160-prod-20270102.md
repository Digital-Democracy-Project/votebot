# REPORT (prod agent, 2027-01-02): VoteBot `d2d11603292adafc0c7568aad6bbeffe268ebb92` released, checks pass
- **One restart**, 20:40:53 UTC, healthy by 20:41:28. Before: running `ddff8a58`, clean checkout, tree diff 20 files +649 -148; 0 chat messages in the 10 minutes before. Not run: the test suite.
- Checkout is detached at the pin; image built from it. Rollback tag `votebot-ddp-next:pre-d2d1160`.
- Environment file hash equal before and after (no render).
- Health 200, ready 200; chat socket on the main name with the allowed origin: 101; allowed origins 4 (setting unchanged); broker address in the container: private door yes; usage-summary 404 (still off); 0 Traceback; Slack tokens unset.
- Request status counts in the first minute: 7 x 200, 1 x 404 (my route check).
- **Stage chat address:** scheme `wss`, path `/ws/chat`, on the public site's domain, which the proxy sends to this VoteBot 3.0 container.
