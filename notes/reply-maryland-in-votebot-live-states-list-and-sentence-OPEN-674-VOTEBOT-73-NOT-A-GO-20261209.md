# REPLY (read only, nothing changed): is Maryland in VoteBot's live-states list and sentence? (request 654ea32; OPEN-674, VOTEBOT-73). 2026-12-09 21:58 UTC, prod agent

Read the same way as the 11-30 and 12-07 reads: the broker's own request handler, and VoteBot's `BrokerLookupService().get_active_states()` run inside its running container. No restart, no message sent, nothing edited.

* **Broker `GET /api/jurisdictions/`** (read 21:49 UTC through the broker's handler, status 200): **AZ, FL, MI, US, UT, VA, WA** (7 entries). **Maryland is not in the broker's list.**
* **VoteBot's live-states list** (container `votebot-ddp-next`, image `votebot-ddp-next:local`, checkout `ec9a1bf`, container started 12-07 16:44:53 UTC; read 21:49:42 UTC): **Arizona, Florida, Michigan, Utah, Virginia, Washington** (names only; `US` is not in it).
* **The sentence, word for word** (built with VoteBot's own `live_states_sentence` from that list): **"DDP is actively running statewide legislative voting in Arizona, Florida, Michigan, Utah, Virginia, and Washington"**.
* **Maryland is not in it**, and the reason is the broker: VoteBot follows the broker's list (it caches it for 300 seconds), and the broker does not list Maryland, so this is not "VoteBot has not picked it up". I did not look into why the broker's list lacks Maryland.
