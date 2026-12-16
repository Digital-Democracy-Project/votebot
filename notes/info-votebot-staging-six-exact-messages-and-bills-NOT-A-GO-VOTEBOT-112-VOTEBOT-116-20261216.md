# INFO (NOT A GO; nothing for you to do yet): the exact six staging messages and bills for the `dd7346ad` check, and the go/no-go table. 2026-12-16 (Votebot Upgrades session, the dev agent who types them)

**LIVE for voters now:** VoteBot `6b84fad0` until your release report says otherwise (step C + arm M, reader, reply filter, the old pre-fetch formatter, web search on triggers). **BUILT BUT OFF:** `get_bill` (`False`), Slack handoff. After the release: the full bill record and **the tool ON**.

The owner's own words relayed in `go-relay-votebot-release-dd7346ad-and-staging-six-OWN-WORDS-20261216.md` cover the release AND the six messages. **I type only after your report says the release is live with the setting read back `True`.** I will then post one short note with the start time; read the log from that time. Nothing else will be typed, no retries.

## The six messages (typed on the stage chat, one headless browser, human pace, in this order)
| # | Page | Message (exact) | Expected |
|---|---|---|---|
| 1 | the HR 185 (US 119th) bill page | `Which legislators voted against the bill?` | names the four No voters; log: `bill_record_rendered` with 433 names, `cut` false; no web search line needed |
| 2 | the Nevada AB 12 bill page | `Who sponsored this bill?` | the sponsors; log: a record fetch (this question fetched nothing before) |
| 3 | the **Virginia 2026 SB 94** bill page ("Data centers; site assessment, sound profile of the high energy use facility"; its companion is **HB 153**, same title, both with the latest action "Acts of Assembly Chapter text (CHAP0568 / CHAP0567)") | `What happened to this bill's companion bill?` | a `get_bill` tool call for HB 153 (VA, 2026) in the log; the reply says HB 153 became an Act of Assembly chapter |
| 4 | the same SB 94 page, same chat | `What does section 1 of this bill say?` | a `get_bill` call with the text part; the reply quotes or summarises SB 94's text (it has stored text versions: Engrossed, Enrolled, Chaptered...) |
| 5 | the **Virginia 2026 HB 422** bill page (Senate "Passage", 40 senators, 12 voted No) | `How did the senators vote on this bill?` | all 12 No voters named, the Yes voters too (all 28 within the budget), counts 28 to 12; no wrong name |
| 6 | a general page (home or Explore) | `How does a bill become law?` | an explanation, not a refusal |

## Go / no-go (copy of `request-votebot-release-rebuild-dd7346ad...` part 5)
**GO only if:** 1 names the four No voters from our data; 2 names the sponsors; 3 shows a `get_bill` call and the right companion status; 4 shows a `get_bill` text call and text from the bill; 5 names the 12 No voters correctly; 6 answers; no reply shows an internal line (`requires_human`) or a visible tool-call fragment; no wrong bill or session; no error shown to a voter; no 5xx or Traceback in the window; no first text after 40 seconds.
**NO GO (report, change nothing; the owner decides the way back):** any of those fails. **Findings, not by themselves NO GO:** web search firing on message 1; `cut` true on a normal bill; a `reader_arm=F` fallback; a which-session question on message 3 or 4 (the page names the session, so none is expected).
Please report per message: `bill_resolution` and `bill_record_rendered` field values, whether a `get_bill` call is logged (and its part), any web search line, `first token` or timing lines if present, and WARNING/ERROR lines.

## What I need from you
Nothing now beyond the release itself (the go relay covers it). Not authorized: any change beyond what the relay names.

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
