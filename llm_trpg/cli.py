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
                "Commands: /save, /quit, /state, /lines, /line <text>, /roll hidden|exterior|history, /categories, /draw random|<category>, /speculate <text>, /finale, /epilogue, /complete, /help",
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
                state.record("rules", f"Safety line added: {safety_line}")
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
            state.record("rules", "Final Chapter started. Synthesize all Speculations into one scary PG phenomenon.")
            _autosave(config.game.auto_save, state, session_path)
            print("Final Chapter started", file=output_stream)
            _continue_with_gm(
                client,
                model,
                prompts,
                rules,
                state,
                rating=config.game.rating,
                temperature=config.openai.temperature,
                auto_save=config.game.auto_save,
                session_path=session_path,
                output_stream=output_stream,
            )
            continue
        if line == "/epilogue":
            state.phase = "epilogue"
            state.record("rules", "Epilogue started. Return safely and introduce the Eighth Seven Mystery rumor.")
            _autosave(config.game.auto_save, state, session_path)
            print("Epilogue started", file=output_stream)
            _continue_with_gm(
                client,
                model,
                prompts,
                rules,
                state,
                rating=config.game.rating,
                temperature=config.openai.temperature,
                auto_save=config.game.auto_save,
                session_path=session_path,
                output_stream=output_stream,
            )
            continue
        if line == "/complete":
            state.phase = "complete"
            state.record("rules", "Session marked complete.")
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
            state.record("rules", _table_roll_summary(roll))
            _autosave(config.game.auto_save, state, session_path)
            print(_table_roll_summary(roll), file=output_stream)
            _continue_with_gm(
                client,
                model,
                prompts,
                rules,
                state,
                rating=config.game.rating,
                temperature=config.openai.temperature,
                auto_save=config.game.auto_save,
                session_path=session_path,
                output_stream=output_stream,
            )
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
            state.record("rules", _danger_keyword_summary(turn))
            _autosave(config.game.auto_save, state, session_path)
            print(
                f"Danger Keyword {turn.round_number}/3 [{turn.category}] d6={turn.die_roll}: {turn.keyword}",
                file=output_stream,
            )
            _continue_with_gm(
                client,
                model,
                prompts,
                rules,
                state,
                rating=config.game.rating,
                temperature=config.openai.temperature,
                auto_save=config.game.auto_save,
                session_path=session_path,
                output_stream=output_stream,
            )
            continue
        if line.startswith("/speculate "):
            speculation = line.removeprefix("/speculate ").strip()
            try:
                turn = engine.record_speculation(speculation)
            except (RuntimeError, ValueError) as exc:
                print(f"Cannot record Speculation: {exc}", file=output_stream)
                continue
            state.record("user", f"Speculation {turn.round_number}: {turn.speculation}")
            state.record("rules", f"Speculation {turn.round_number}/3 recorded: {turn.speculation}")
            _autosave(config.game.auto_save, state, session_path)
            print(f"Speculation {turn.round_number}/3 recorded", file=output_stream)
            _continue_with_gm(
                client,
                model,
                prompts,
                rules,
                state,
                rating=config.game.rating,
                temperature=config.openai.temperature,
                auto_save=config.game.auto_save,
                session_path=session_path,
                output_stream=output_stream,
            )
            continue

        state.record("user", line)
        reply = client.chat(
            model=model,
            messages=_conversation_messages(prompts, rules, state, rating=config.game.rating),
            temperature=config.openai.temperature,
        )
        reply = _sanitize_gm_reply(reply, state)
        state.record("assistant", reply)
        print(reply, file=output_stream)
        _autosave(config.game.auto_save, state, session_path)

    _autosave(config.game.auto_save, state, session_path)
    return 0


def _continue_with_gm(
    client: OpenAICompatibleClient,
    model: str,
    prompts: PromptBook,
    rules: RuleBook,
    state: SessionState,
    *,
    rating: str,
    temperature: float,
    auto_save: bool,
    session_path: Path,
    output_stream,
) -> None:
    reply = client.chat(
        model=model,
        messages=_conversation_messages(prompts, rules, state, rating=rating),
        temperature=temperature,
    )
    reply = _sanitize_gm_reply(reply, state)
    state.record("assistant", reply)
    print(reply, file=output_stream)
    _autosave(auto_save, state, session_path)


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
    messages = [
        {
            "role": "system",
            "content": f"{_system_context(prompts, rules, rating=rating)}\n\n# Current session state\n{_session_state_context(state)}",
        }
    ]
    for entry in state.transcript[-12:]:
        if entry.role not in {"user", "assistant"}:
            continue
        role = entry.role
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
            "weather, architecture, and light effects. Avoid oily, viscous, metallic-smell, "
            "old-penny, injury, or impact language. The player character always returns safely."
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


def _danger_keyword_summary(turn) -> str:
    return f"Danger Keyword {turn.round_number}/3: {turn.keyword} ({turn.category}, d6={turn.die_roll})"


def _state_summary(state: SessionState) -> str:
    return (
        f"Session {state.session_id}: phase={state.phase}, model={state.model}, "
        f"danger_keywords={len(state.danger_turns)}/3"
    )


def _session_state_context(state: SessionState) -> str:
    lines = [
        f"Session ID: {state.session_id}",
        f"Phase: {state.phase}",
        f"Language: {state.language}",
        f"Safety lines: {', '.join(state.safety_lines) if state.safety_lines else '(none recorded)'}",
        f"Character name: {state.character_name or '(not recorded)'}",
        f"Hidden Circumstance: {state.hidden_circumstance or '(not rolled yet)'}",
        f"Old School Exterior: {state.old_school_exterior or '(not rolled yet)'}",
        f"Old School History: {state.old_school_history or '(not rolled yet)'}",
    ]
    if state.danger_turns:
        lines.append("Danger Keywords and Speculations:")
        for turn in state.danger_turns:
            speculation = turn.speculation or "(awaiting player Speculation)"
            lines.append(
                f"- {turn.round_number}/3 {turn.keyword} [{turn.category}, d6={turn.die_roll}] -> Speculation: {speculation}"
            )
        active = next((turn for turn in state.danger_turns if not turn.speculation), None)
        if active:
            lines.append(
                f"Active Danger Keyword awaiting Speculation: {active.round_number}/3 {active.keyword}"
            )
            lines.append("Do not ask for a Speculation about any other trace.")
    else:
        lines.append("Danger Keywords and Speculations: (none drawn yet)")
    lines.append(f"Next GM duty: {_next_gm_duty(state)}")
    return "\n".join(lines)


def _next_gm_duty(state: SessionState) -> str:
    if state.phase == "setup":
        return "Collect character details and difficult elements, then frame the old school entrance."
    if state.phase == "school_setup":
        missing = _missing_setup_roll_commands(state)
        if missing:
            return f"Ask for the remaining setup roll commands: {', '.join(missing)}."
        return "Respond to the latest player action while incorporating the completed setup rolls."
    if state.phase == "school_ready":
        return "Frame entering exploration and invite one concrete action."
    if state.phase == "danger_keywords":
        awaiting = next((turn for turn in state.danger_turns if not turn.speculation), None)
        if awaiting:
            return f"Present Danger Keyword {awaiting.round_number}/3 in the scene and ask the player for a Speculation."
        return "Respond to the latest Speculation and invite the next concrete action."
    if state.phase == "finale_ready":
        return "All three Speculations are recorded; ask to begin the Final Chapter or proceed if requested."
    if state.phase == "finale":
        if _has_player_turn_after_finale_started(state):
            return "Resolve the player's escape action and return them safely; do not ask for another escape action."
        return "Synthesize all recorded Speculations into one scary PG phenomenon and show a safe return."
    if state.phase == "epilogue":
        return "Show everyday life afterward and name the new Eighth Seven Mystery rumor."
    if state.phase == "complete":
        return "The session is complete; do not continue the story unless the player asks for reflection."
    return "Keep play moving one concrete step at a time."


def _missing_setup_roll_commands(state: SessionState) -> list[str]:
    missing = []
    if not state.hidden_circumstance:
        missing.append("/roll hidden")
    if not state.old_school_exterior:
        missing.append("/roll exterior")
    if not state.old_school_history:
        missing.append("/roll history")
    return missing


def _sanitize_gm_reply(reply: str, state: SessionState) -> str:
    text = reply.strip()
    if text.startswith("/") and "\n" not in text:
        missing = _missing_setup_roll_commands(state)
        if missing:
            commands = ", ".join(f"`{command}`" for command in missing)
            return f"Please run the remaining setup roll commands: {commands}."
        return "Please choose your next action in character."
    active = _active_danger_turn(state)
    if active and not _keyword_is_visible(active.keyword, text):
        keyword = _clean_keyword(active.keyword)
        text = f"{text}\n\nA clear trace appears: {keyword}. What does this trace mean?"
    return text


def _active_danger_turn(state: SessionState):
    if state.phase != "danger_keywords":
        return None
    return next((turn for turn in state.danger_turns if not turn.speculation), None)


def _clean_keyword(keyword: str) -> str:
    return keyword.split(". ", 1)[1] if ". " in keyword else keyword


def _keyword_is_visible(keyword: str, text: str) -> bool:
    haystack = text.lower()
    words = [
        word
        for word in _clean_keyword(keyword).lower().replace("-", " ").split()
        if len(word.strip(".,!?;:")) > 4
    ]
    return any(word.strip(".,!?;:") in haystack for word in words)


def _has_player_turn_after_finale_started(state: SessionState) -> bool:
    finale_index = None
    for index, entry in enumerate(state.transcript):
        if entry.role == "rules" and entry.content.startswith("Final Chapter started"):
            finale_index = index
    if finale_index is None:
        return False
    return any(entry.role == "user" for entry in state.transcript[finale_index + 1 :])
