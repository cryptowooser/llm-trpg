from __future__ import annotations

import argparse
from pathlib import Path
import sys
from uuid import uuid4

from .client import OpenAICompatibleClient
from .config import load_config
from .game import GameEngine
from .prompts import PromptBook
from .rules import RuleBook
from .state import SessionState, load_session, save_session


def main(
    argv: list[str] | None = None,
    *,
    input_stream=sys.stdin,
    output_stream=sys.stdout,
) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "play":
        return _play(args, input_stream=input_stream, output_stream=output_stream)

    parser.print_help(file=output_stream)
    return 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="llm-trpg")
    subparsers = parser.add_subparsers(dest="command")

    play = subparsers.add_parser("play", help="Start or resume a solo TRPG session")
    play.add_argument("--config", default="config.toml", help="Path to config TOML")
    play.add_argument("--session-id", default=None, help="Stable id for the save file")
    play.add_argument("--resume", action="store_true", help="Resume the session save if it exists")
    return parser


def _play(args, *, input_stream, output_stream) -> int:
    config = load_config(args.config)
    client = OpenAICompatibleClient(
        config.openai.base_url,
        api_key=config.openai.api_key,
        timeout=config.openai.timeout,
    )
    model = config.openai.model or client.discover_model()

    rules = RuleBook.from_csv(config.game.rules_csv)
    prompts = PromptBook.from_dir(config.game.prompts_dir)
    session_id = args.session_id or uuid4().hex
    session_path = config.game.save_dir / f"{session_id}.json"

    if args.resume and session_path.exists():
        state = load_session(session_path)
        state.model = model
        print(f"Resumed session {state.session_id} using model: {model}", file=output_stream)
    else:
        state = SessionState.new(
            session_id=session_id,
            model=model,
            language=config.game.language,
            safety_filter=config.game.safety_filter,
        )
        print(f"Started session {state.session_id} using model: {model}", file=output_stream)
        welcome = client.chat(
            model=model,
            messages=_opening_messages(prompts, rules, rating=config.game.rating),
            temperature=config.openai.temperature,
        )
        state.record("assistant", welcome)
        print(welcome, file=output_stream)
        _autosave(config.game.auto_save, state, session_path)

    engine = GameEngine(rules, state)
    for raw_line in input_stream:
        line = raw_line.rstrip("\n")
        if not line:
            continue
        if line == "/quit":
            _autosave(True, state, session_path)
            print(f"Session saved to {session_path}", file=output_stream)
            return 0
        if line == "/save":
            save_session(state, session_path)
            print(f"Session saved to {session_path}", file=output_stream)
            continue
        if line == "/state":
            print(_state_summary(state), file=output_stream)
            continue
        if line == "/help":
            print(
                "Commands: /save, /quit, /state, /lines, /line <text>, /roll hidden|exterior|history, /categories, /draw random|<category>, /finale, /epilogue, /complete, /help",
                file=output_stream,
            )
            continue
        if line == "/lines":
            lines = ", ".join(state.safety_lines) if state.safety_lines else "(none recorded)"
            print(f"Safety lines: {lines}", file=output_stream)
            continue
        if line.startswith("/line "):
            safety_line = line.removeprefix("/line ").strip()
            if safety_line:
                state.safety_lines.append(safety_line)
                state.record("system", f"Safety line added: {safety_line}")
                _autosave(config.game.auto_save, state, session_path)
                print(f"Safety line added: {safety_line}", file=output_stream)
            else:
                print("Usage: /line <difficult element to avoid>", file=output_stream)
            continue
        if line == "/categories":
            categories = "\n".join(engine.available_danger_keyword_categories())
            print(categories, file=output_stream)
            continue
        if line == "/finale":
            state.phase = "finale"
            state.record("system", "Final Chapter started. Synthesize all Speculations into one scary PG phenomenon.")
            _autosave(config.game.auto_save, state, session_path)
            print("Final Chapter started", file=output_stream)
            continue
        if line == "/epilogue":
            state.phase = "epilogue"
            state.record("system", "Epilogue started. Return safely and introduce the Eighth Seven Mystery rumor.")
            _autosave(config.game.auto_save, state, session_path)
            print("Epilogue started", file=output_stream)
            continue
        if line == "/complete":
            state.phase = "complete"
            state.record("system", "Session marked complete.")
            _autosave(config.game.auto_save, state, session_path)
            print("Session marked complete", file=output_stream)
            continue
        if line.startswith("/roll "):
            table_name = line.removeprefix("/roll ").strip()
            try:
                roll = _roll_named_table(engine, table_name)
            except ValueError as exc:
                print(str(exc), file=output_stream)
                continue
            state.record("system", _table_roll_summary(roll))
            _autosave(config.game.auto_save, state, session_path)
            print(_table_roll_summary(roll), file=output_stream)
            continue
        if line.startswith("/draw "):
            category = line.removeprefix("/draw ").strip()
            try:
                if category == "random":
                    turn = engine.draw_random_danger_keyword()
                else:
                    turn = engine.draw_danger_keyword(category)
            except (RuntimeError, ValueError) as exc:
                print(f"Cannot draw Danger Keyword: {exc}", file=output_stream)
                continue
            state.record(
                "system",
                f"Danger Keyword {turn.round_number}/3: {turn.keyword} ({turn.category}, d6={turn.die_roll})",
            )
            _autosave(config.game.auto_save, state, session_path)
            print(
                f"Danger Keyword {turn.round_number}/3 [{turn.category}] d6={turn.die_roll}: {turn.keyword}",
                file=output_stream,
            )
            continue

        state.record("user", line)
        reply = client.chat(
            model=model,
            messages=_conversation_messages(prompts, rules, state, rating=config.game.rating),
            temperature=config.openai.temperature,
        )
        state.record("assistant", reply)
        print(reply, file=output_stream)
        _autosave(config.game.auto_save, state, session_path)

    _autosave(config.game.auto_save, state, session_path)
    return 0


def _opening_messages(prompts: PromptBook, rules: RuleBook, *, rating: str = "scary-pg") -> list[dict[str, str]]:
    system = _system_context(prompts, rules, rating=rating)
    return [
        {"role": "system", "content": system},
        {
            "role": "user",
            "content": (
                "Start a new English solo session. Greet the player briefly, explain that "
                "they control one character, and ask for their character name, appearance, "
                "personality, and any difficult elements to avoid."
            ),
        },
    ]


def _conversation_messages(
    prompts: PromptBook,
    rules: RuleBook,
    state: SessionState,
    *,
    rating: str = "scary-pg",
) -> list[dict[str, str]]:
    messages = [{"role": "system", "content": _system_context(prompts, rules, rating=rating)}]
    for entry in state.transcript[-12:]:
        role = entry.role if entry.role in {"user", "assistant", "system"} else "user"
        messages.append({"role": role, "content": entry.content})
    return messages


def _system_context(prompts: PromptBook, rules: RuleBook, *, rating: str = "scary-pg") -> str:
    role_names = [
        name
        for name in [
            "core_gm",
            "rules_arbiter",
            "safety_guide",
            "phase_setup",
            "phase_exploration",
            "finale_synthesizer",
        ]
        if name in prompts.prompts
    ]
    prompt_context = prompts.combine(role_names) if role_names else ""
    rating_context = _rating_context(rating)
    rule_context = rules.english_context(
        [
            "Things to Prepare",
            "Chapter 0: Decide the Members",
            "Chapter 1: We Ended Up Gathering at the Old School Building",
            "Chapter 2: Into the Old School Building",
            "Obtain a Danger Keyword and Speculate!",
            "Final Chapter",
            "Welcome Back! - Or, the Eighth Seven Mystery",
        ]
    )
    return f"{prompt_context}\n\n# Content rating\n{rating_context}\n\n# English rules excerpt\n{rule_context}".strip()


def _rating_context(rating: str) -> str:
    if rating == "scary-pg":
        return (
            "Use a scary PG, family-friendly haunted-school tone. Keep scenes eerie, "
            "suspenseful, and strange, but never cruel, humiliating, or beyond "
            "a PG rating. Use safe spooky imagery such as mist, dust, chalk, shadows, "
            "ivy, cold air, echoes, slime, warped light, or impossible geometry. Avoid "
            "anatomy-focused, harm-focused, or fluid-comparison imagery, even when saying "
            "what something is not. Prefer abstract shapes, sounds, school objects, "
            "weather, architecture, and light effects. The player character always "
            "returns safely."
        )
    return f"Use the configured content rating: {rating}."


def _autosave(enabled: bool, state: SessionState, session_path: Path) -> None:
    if enabled:
        save_session(state, session_path)


def _roll_named_table(engine: GameEngine, table_name: str):
    if table_name == "hidden":
        return engine.roll_hidden_circumstance()
    if table_name == "exterior":
        return engine.roll_old_school_exterior()
    if table_name == "history":
        return engine.roll_old_school_history()
    raise ValueError("Usage: /roll hidden|exterior|history")


def _table_roll_summary(roll) -> str:
    return f"{roll.label} d6={roll.die_roll}: {roll.result}"


def _state_summary(state: SessionState) -> str:
    return (
        f"Session {state.session_id}: phase={state.phase}, model={state.model}, "
        f"danger_keywords={len(state.danger_turns)}/3"
    )
