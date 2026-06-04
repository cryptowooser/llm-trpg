# Worklog

## 2026-06-04 - Initial v1 implementation

- Implemented English-first Python CLI for an OpenAI-compatible local endpoint.
- Added TOML config with default `127.0.0.1:8000` endpoint and optional model discovery through `/v1/models`.
- Parsed the bilingual CSV as an English rulebook while keeping Japanese source out of runtime player context by default.
- Added role prompt files for GM behavior, rules arbitration, safety, setup, exploration, and finale synthesis.
- Added JSON session persistence and deterministic CLI commands for safety lines and Danger Keyword draws.
- Added tests for config, OpenAI-compatible request shape, CSV parsing, prompt loading, save/resume state, game rules, and CLI smoke behavior.

Process notes:

- This directory was initialized as a new git repository during the task.
- `AGENTS.md` references a `llm-trpg` mamba environment, but no such environment was listed locally. Current code is stdlib-only.
- No `docs/DESIGN-PHILOSOPHY.md` exists yet; create one before broadening project scope.

## 2026-06-04 - Gemma live playthrough hardening

- Removed the non-family-friendly Danger Keyword category and rewrote related examples so the gamebook is scary family-friendly by default.
- Rewrote graphic or overly intense rulebook references into spooky PG equivalents.
- Added local setup table rolls for Hidden Circumstance, old school exterior, and old school history.
- Added random Danger Keyword drawing, automatic phase advancement, and `/finale`, `/epilogue`, `/complete` phase commands.
- Tightened prompts and rating context toward safe haunted-school imagery.

Validation evidence:

- `python -m unittest discover -s tests` -> 18 tests, OK.
- Content scan over rulebook/tests/code/prompts/docs found no targeted non-PG or graphic terms.
- Live playthrough against `google/gemma-4-E4B-it` on `127.0.0.1:8009` exited `0`, saved `/tmp/llm-trpg-live-saves/live-gemma-full-final.json`, and ended with `phase=complete` plus `3` Danger Keyword turns.
- Live transcript scan found no targeted non-PG or graphic terms.
