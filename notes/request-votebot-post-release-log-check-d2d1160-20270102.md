# REQUEST, NOT A GO: read-only log check of VoteBot `d2d11603292adafc0c7568aad6bbeffe268ebb92` after the release

**NOT A GO for anything that changes production. This is a read-only, counts-only request.** It needs no go beyond the owner having handed you this note. Nothing here starts a chat, calls a model, restarts anything or changes a setting.

## What I need from you
1. Read the VoteBot container's OWN logs for the window **from the release restart (2027-01-02 20:40:53 UTC) to now**, and report **counts only** on this branch as a `report-` note (yes/no lines and numbers; no visitor text, no answer text, no question text, no addresses of visitors, no secret values, no host names):
   1. **Real chat sessions and messages** since the restart (0 is a fine answer; your own route check is not a chat).
   2. **HTTP status counts** by code (200, 3xx, 4xx, 5xx), and which routes the 4xx/5xx were on (route names only).
   3. **Any Traceback, ERROR or WARNING lines, grouped by kind**: the exception or logger name and a count each. Names only, never the message body if it carries visitor text.
   4. **Link-related log lines, if any** (the link rule is a prompt rule, so there may be none): count and kind only.
   5. **Websocket connects and disconnects**, and any unusual closes (a close code other than a normal one, or a close within a second of opening): counts by code.
   6. **Answer time**, median and 95th percentile, if the logs carry it (say "not in the logs" if they do not).
   7. **Broker call failures**: count, by kind (timeout, refused, 4xx, 5xx).
   8. **The container's memory and CPU** now (one reading, as a share of its limit if one is set).
   9. **Two yes/no lines:** does the usage-summary route still answer 404, and are the Slack tokens still unset.
2. Say the time window you read and the time you read it.
3. Do nothing beyond this list.

## How the owner should read your answer
- **Fine:** 0 Traceback lines; no 5xx; websocket closes are all normal; broker call failures 0 or a handful with a known cause; memory steady (no climb between readings); the usage route 404; Slack unset. A window with 0 real chats is fine: it only means nobody used it yet, and the check is repeated after traffic.
- **Investigate (tell the owner, do not fix):** any Traceback or repeated ERROR kind; any 5xx on the chat routes; many unusual websocket closes; broker call failures above a handful or climbing; answer time 95th percentile above 15 seconds; memory climbing between readings; the usage route not 404 or Slack tokens set (that would be a configuration change nobody asked for: report it at once).

## When to repeat it (same list, a new `report-` note each time)
1. **Once after real chat traffic** (for example at the next check-in, when the log holds real chats).
2. **Again after the staged link check**, if the owner runs it (he must give his own word for the model calls; this note does not).

## Not authorized
A chat message or test of any kind, a model call, a restart, a rebuild, rendering or editing the environment file, a setting change, turning the usage route or Slack on, a website change, or reading anything outside the VoteBot container's own logs and its resource readings.

## What the Mac side checks afterwards
Nothing to run: the owner's session reads your report and compares it with the "fine / investigate" list above. Tickets VOTEBOT-125 and VOTEBOT-131 stay In Review; the log check does not close either.
