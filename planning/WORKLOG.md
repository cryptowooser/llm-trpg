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
