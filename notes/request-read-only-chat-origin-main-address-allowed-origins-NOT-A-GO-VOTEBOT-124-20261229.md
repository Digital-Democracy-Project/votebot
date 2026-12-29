# REQUEST, READ ONLY, NOT A GO: is the main address allowed to open the chat? (VOTEBOT-124; prod finding `br:7dafe920c`, Broker Upgrades' reply `br:915c57f4e`)

**This changes nothing in production and approves nothing. No restart, no setting change, no secrets: names and status words only.**

## What I need from you (first)
ONE read, if you can do it without a restart: from the host, open a WebSocket handshake to the running VoteBot's chat route (`/ws/chat`, through the public chat address the website uses today) with the header `Origin: https://digitaldemocracyproject.org`, and report ONLY the status word (expected `101`), then the same with `Origin: https://www.digitaldemocracyproject.org` (expected `101` too, see below). If a handshake from the host is awkward, say so and skip it: the answer below already rests on code and on your own earlier read.

## Why I am asking (plain words)
Broker Upgrades answered that the main website's server block passes `/ws/chat` through to VoteBot and does not look at the Origin. The only other gate is VoteBot's own `ALLOWED_ORIGINS`. Question: after the DNS switch, would VoteBot refuse the chat (403) when the page is on the main address?

## What I found (read from VoteBot `main`, nothing run)
1. `ALLOWED_ORIGINS` is read once, as a list, in `src/votebot/config.py` (`allowed_origins`) and used ONLY as `allow_origins` of Starlette's `CORSMiddleware` (`src/votebot/main.py`, the CORS block). That middleware answers browser HTTP requests (it adds the allow-origin header). It does not run for WebSocket connections.
2. The chat route is `@router.websocket("/ws/chat")` (`src/votebot/api/routes/websocket.py`). I searched `src/` for any Origin check: none. It reads only `x-forwarded-for` and `user-agent`.
3. So `ALLOWED_ORIGINS` cannot make the chat answer 403 on the main name. It matters only for ordinary HTTP calls made by a browser from another site.
4. Your own read, `br`/`vb:d116129` (12-21): VoteBot runs with EXACTLY four origins: dev, stage, `https://votebot.digitaldemocracyproject.org` and `https://digitaldemocracyproject.org` (the main apex is IN the list; `www` is NOT: its health call returned 200 with no allow-origin header). The shipped defaults file (`infrastructure/docker/prod.env.defaults`) carries the same four.
5. Your earlier chat-address read (the chat answered 101 from every website Origin including the main one) agrees with point 3.

## Conclusion (mine, not verified live)
No VoteBot change is needed for the main address. No restart. If your handshake answers anything but 101 for the apex Origin, stop and tell me: that would contradict the code and I would write the smallest change request then.

## What would matter only for HTTP callers
If any page on `www` calls VoteBot's HTTP routes directly from the browser, it would be refused by CORS (not by the chat). The chat widget uses the WebSocket only (to my reading); that is a website question, not a VoteBot one.

## Not authorized
Any restart or recreate; any change to `ALLOWED_ORIGINS`, to the host file, or to any setting; reading a secret value; any request to a chat route other than the handshake status word.
