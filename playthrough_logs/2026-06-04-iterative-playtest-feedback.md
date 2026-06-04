# Iterative Playtest Feedback - 2026-06-04

This file summarizes three adaptive Gemma playthroughs run against
`http://127.0.0.1:8009/v1` on 2026-06-04.

## Iteration 1: Nori

Log: `playthrough_logs/2026-06-04-iter1-nori-adaptive.md`

What improved:
- Rules events appeared as `Rules Engine` entries instead of chat `System` entries.
- Speculations were attached to Danger Keyword turns.

Feedback implemented afterward:
- Random Danger Keyword draws now avoid repeating an exact keyword while alternatives exist.
- Setup prompt wording now says old-school details come from local setup rolls, not GM invention.
- Table results that conflict with character facts must be adapted without changing the character.
- Danger Keywords must be shown directly rather than replaced by an unrelated trace.

## Iteration 2: Aki

Log: `playthrough_logs/2026-06-04-iter2-aki-adaptive.md`

What improved:
- Danger Keywords were distinct.
- Setup rolls were present before the school was fully framed.
- The finale included a player action before the epilogue command.

Feedback implemented afterward:
- Bare GM slash-command replies are sanitized into prose prompts.
- The state block prominently calls out the active Danger Keyword awaiting Speculation.
- Stored Speculations strip duplicated `Speculation N:` prefixes.
- Safety guidance now avoids texture and scent language that made the tone harsher than intended.

## Iteration 3: Emi

Log: `playthrough_logs/2026-06-04-iter3-emi-adaptive.md`

What improved:
- Setup, rolls, player actions, and Speculations stayed in a readable turn order.
- Repeated keywords did not occur.
- Redundant Speculation prefixes were removed from state.

Feedback implemented afterward:
- If the GM misses the active Danger Keyword, the orchestrator appends a clear trace prompt for it.
- If the player has already acted after the Final Chapter starts, the state block instructs the GM to resolve the escape safely instead of asking again.

## Current Result

The current orchestrator is more defensive: rules state is structured, active
keywords are hard to miss, setup rolls are authoritative, and finale resolution
has a clearer handoff from manifestation to safe return.
