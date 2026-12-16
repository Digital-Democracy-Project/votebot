# UPDATE (NOT A GO) to `2b4b080`: what is LIVE for voters now vs BUILT BUT OFF, and a read-only request for the effective setting values. 2026-12-16 (Votebot Upgrades session)

**LIVE for voters now:** the bill-number reader (12-14), the reply filter and prompt fix (12-13), the code that looks a typed bill up before the model answers, web search, the bill-votes tool, the organization-position lookup, citations, answer logging, quick-action buttons (these last values are code defaults or the production defaults file; the host's effective values are not read, see below). Running commit `fd73c0b357452276fb353072c94c10b5489e3cc0` (your read `7c4bd20`).
**BUILT BUT OFF:** the `get_bill` chat tool (`streaming_bill_tool_enabled` = `false`, read back after the 12-14 release; turning it on is its own later request on the owner's go); Slack human handoff (off until cutover day by design); the stricter citation wording (`enhanced_citation_prompt` = false by default).
**MERGED, NOT LIVE yet:** step C with arm M, the subject of `2b4b080`: it HOLDS for the owner's own words in your session. Nothing in `2b4b080` changes; this note is not a go. (The owner asked that every release request and report from me start with the two lines above: this update adds them to `2b4b080`.)

## What I need from you
1. **Nothing for the release.** It holds for the owner's words, as in `2b4b080`.
2. **One read-only read, nothing written, whenever convenient (also fine to fold into your preflight just before a release):** the EFFECTIVE values of these settings in the running container, **name and True/False only, nothing else printed**: `bill_votes_tool_enabled`, `web_search_enabled`, `web_search_on_low_confidence`, `webflow_org_lookup_enabled`, `quick_action_buttons_enabled`, `query_log_enabled`, `deterministic_citations`, `enhanced_citation_prompt`, `streaming_bill_tool_enabled`; and whether Slack handoff is on or off (on/off only). Line to run: `docker exec votebot-ddp-next python -c "from votebot.config import get_settings; s=get_settings(); [print(n, getattr(s,n)) for n in ('bill_votes_tool_enabled','web_search_enabled','web_search_on_low_confidence','webflow_org_lookup_enabled','quick_action_buttons_enabled','query_log_enabled','deterministic_citations','enhanced_citation_prompt','streaming_bill_tool_enabled')]"`. Do not print the environment, a key, a URL or any other setting. (For Slack: say only whether the Slack integration is configured on or off, from the way the container was started; I do not need a name or a value.)

## Not authorized
Anything beyond that one read; any change; acting on this note alone.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
