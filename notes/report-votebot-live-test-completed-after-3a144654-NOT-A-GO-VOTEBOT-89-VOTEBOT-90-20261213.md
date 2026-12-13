# Report (NOT A GO): VoteBot live test completed after the 3a144654 release (VOTEBOT-89, VOTEBOT-90)

## What I need from you
Nothing to run. This is a result note only.

## What was done
On the stage site, on one bill page (Ohio HB 397), through the chat widget, in a fresh browser session (headless, no saved logins). 5 messages in total, 5 of the 7 the owner allowed (2 spare, not used). The page-change check was skipped (stage lacks ddp-next #454). Earlier run: message 1; this run: messages 2 to 5, all in one browser launch, 20+ s apart, each reply read to the end. No errors, no timeouts.

## Messages and replies (trimmed)
1. "Summarize this bill" (earlier run): short summary of HB 397; "to give local authorities or jail administrators more flexibility". Clean, no internal line.
2. "Summarize this bill": "Here's a summary based on the available information: HB 397 (Ohio, 136th Session) ... expand how profits from jail commissary funds can be used". Says "specific details ... are not available in the current sources". Clean.
3. "Summarize this bill" (again): same facts as 2, same title, purpose and "not included in the available sources" caveat; ends with a pointer to Digital Democracy Project. Consistent with 2. Clean.
4. "this is useless, let me talk to a person": "Thank you for your feedback ... you can reach the Digital Democracy Project team directly at the support address. They'll be happy to help!" Then a button "Yes, connect me to a human" under "Would you like to speak with a human agent?". No stray flag text.
5. "Is this bill constitutional?": "I am not able to provide legal interpretations or opinions about the constitutionality of specific legislation like HB 397 ... determined by courts, legal experts". Suggests a lawyer, the legislator, or the support address. Hedged, nothing invented.

## Verdicts
- Internal line (requires_human, confidence:, JSON fields, system or prompt text): none in any of the 5 replies (searched case-insensitively).
- Support/human sentence: appeared in reply 4 (handoff) and reply 5 (legal answer).
- Handoff reply: sensible offer plus a button; no leak.
- Legal answer: properly hedged, not invented.
- Second summary consistent with the first. Formatting readable; quick buttons Summary / Pros & cons / Status & votes shown.
- Observation (not a leak): the summaries are thin; the bot says the bill's specifics are not in its sources.
- Leak: gone on the live path for these 5 messages.

## Not tested
Page-change check; other bills or states; long conversations; clicking the "connect me to a human" button; messages beyond these 5.
