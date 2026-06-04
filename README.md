# LLM TRPG Gamemaster

English-first solo CLI for playing *The Seven-Seven Mysteries of the Old-Old
School Building* with an LLM facilitator over an OpenAI-compatible endpoint.

The program owns rules state, dice rolls, table lookups, and saves. The LLM
provides narration, pacing, and prompts through role files in `prompts/`.

## Setup

Python 3.12 is enough for the current implementation. No runtime packages are
required beyond the standard library.

```bash
python -m pip install -r requirements.txt
```

`AGENTS.md` references a `llm-trpg` mamba environment, but that environment was
not present when this project was scaffolded. Create or select the environment
before installing future dependencies.

## Endpoint Config

Edit `config.toml`:

```toml
[openai]
host = "127.0.0.1"
port = 8000
# model = "optional-model-id"
```

If `model` is omitted, the CLI calls `/v1/models` and uses the first returned
model id. Chat calls go to `/v1/chat/completions`.

## Play

Start a session:

```bash
python -m llm_trpg play --config config.toml
```

Use a stable save id:

```bash
python -m llm_trpg play --config config.toml --session-id first-run
```

Resume an existing save:

```bash
python -m llm_trpg play --config config.toml --session-id first-run --resume
```

## CLI Commands

- `/help` shows commands.
- `/save` writes the current session JSON.
- `/quit` saves and exits.
- `/state` prints phase/model/Danger Keyword progress.
- `/lines` lists recorded difficult elements.
- `/line <text>` records a difficult element to avoid.
- `/roll hidden` rolls and records the character's Hidden Circumstance.
- `/roll exterior` rolls and records the old school building exterior.
- `/roll history` rolls and records the old school building history.
- `/categories` lists available Danger Keyword categories.
- `/draw random` picks an available category, rolls a d6, and records one code-owned Danger Keyword.
- `/draw <category>` rolls a d6 against a specific category.
- `/speculate <text>` records the current player's Speculation for the active Danger Keyword.
- `/finale`, `/epilogue`, and `/complete` mark the session phase for a full playthrough.

Rules commands that change the scene, such as `/roll`, `/draw`, `/speculate`,
`/finale`, and `/epilogue`, automatically ask the GM model for the next response
using the updated session state.

The default content target is scary family-friendly: spooky and suspenseful,
within PG haunted-school boundaries.

## Tests

```bash
python -m unittest discover -s tests
```
