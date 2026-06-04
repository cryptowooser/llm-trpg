import io
import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from llm_trpg.cli import main


class FakeChatHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/v1/models":
            self._send_json({"data": [{"id": "cli-model"}]})
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == "/v1/chat/completions":
            self._send_json({"choices": [{"message": {"content": "Welcome to the old school."}}]})
        else:
            self.send_error(404)

    def log_message(self, format, *args):
        return

    def _send_json(self, payload):
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeChatHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.host, self.port = self.server.server_address

    def tearDown(self):
        self.server.shutdown()
        self.thread.join(timeout=2)
        self.server.server_close()

    def test_play_command_discovers_model_starts_session_and_saves(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            config_path = tmp_path / "config.toml"
            save_dir = tmp_path / "saves"
            config_path.write_text(
                "\n".join(
                    [
                        "[openai]",
                        f"host = '{self.host}'",
                        f"port = {self.port}",
                        "",
                        "[game]",
                        "rules_csv = 'kyukyu_kosha_en_jp_by_section.csv'",
                        f"save_dir = '{save_dir}'",
                    ]
                ),
                encoding="utf-8",
            )
            stdout = io.StringIO()
            stdin = io.StringIO("/quit\n")

            exit_code = main(
                ["play", "--config", str(config_path), "--session-id", "cli-test"],
                input_stream=stdin,
                output_stream=stdout,
            )

            session_path = save_dir / "cli-test.json"
            self.assertEqual(exit_code, 0)
            self.assertIn("cli-model", stdout.getvalue())
            self.assertIn("Welcome to the old school.", stdout.getvalue())
            self.assertTrue(session_path.exists())

    def test_play_command_exposes_deterministic_game_controller_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            config_path = tmp_path / "config.toml"
            save_dir = tmp_path / "saves"
            config_path.write_text(
                "\n".join(
                    [
                        "[openai]",
                        f"host = '{self.host}'",
                        f"port = {self.port}",
                        "",
                        "[game]",
                        "rules_csv = 'kyukyu_kosha_en_jp_by_section.csv'",
                        f"save_dir = '{save_dir}'",
                    ]
                ),
                encoding="utf-8",
            )
            stdout = io.StringIO()
            stdin = io.StringIO(
                "\n".join(
                    [
                        "/line camel crickets",
                        "/roll hidden",
                        "/roll exterior",
                        "/roll history",
                        "/categories",
                        "/draw random",
                        "/finale",
                        "/epilogue",
                        "/complete",
                        "/state",
                        "/quit",
                        "",
                    ]
                )
            )

            exit_code = main(
                ["play", "--config", str(config_path), "--session-id", "cli-controller"],
                input_stream=stdin,
                output_stream=stdout,
            )

            session_path = save_dir / "cli-controller.json"
            payload = json.loads(session_path.read_text(encoding="utf-8"))
            output = stdout.getvalue()
            self.assertEqual(exit_code, 0)
            self.assertIn("Safety line added: camel crickets", output)
            self.assertIn("Hidden Circumstance", output)
            self.assertIn("Old School Exterior", output)
            self.assertIn("Old School History", output)
            self.assertIn("List: Danger Keywords - Japanese Ghost Stories", output)
            self.assertIn("Danger Keyword 1/3", output)
            self.assertIn("Final Chapter started", output)
            self.assertIn("Epilogue started", output)
            self.assertIn("Session marked complete", output)
            self.assertIn("phase=complete", output)
            self.assertEqual(payload["safety_lines"], ["camel crickets"])
            self.assertIsNotNone(payload["hidden_circumstance"])
            self.assertIsNotNone(payload["old_school_exterior"])
            self.assertIsNotNone(payload["old_school_history"])
            self.assertEqual(len(payload["danger_turns"]), 1)
            self.assertEqual(payload["phase"], "complete")

    def test_system_prompt_locks_scary_pg_rating(self):
        from llm_trpg.cli import _system_context
        from llm_trpg.prompts import PromptBook
        from llm_trpg.rules import RuleBook

        rules = RuleBook.from_csv("kyukyu_kosha_en_jp_by_section.csv")
        prompts = PromptBook.from_dir("prompts")

        context = _system_context(prompts, rules, rating="scary-pg")

        self.assertIn("scary PG", context)
        self.assertIn("family-friendly", context)
        self.assertIn("safe spooky imagery", context)
        self.assertIn("Do not ask the player to invent old-school setup details", context)

    def test_conversation_messages_include_state_but_skip_rules_engine_transcript_entries(self):
        from llm_trpg.cli import _conversation_messages
        from llm_trpg.prompts import PromptBook
        from llm_trpg.rules import RuleBook
        from llm_trpg.state import SessionState

        rules = RuleBook.from_csv("kyukyu_kosha_en_jp_by_section.csv")
        prompts = PromptBook.from_dir("prompts")
        state = SessionState.new(session_id="abc", model="first-model")
        state.hidden_circumstance = "An investigation request came in."
        state.record("rules", "Danger Keyword 1/3: You hear the sound of a piano")
        state.record("user", "Speculation 1: the piano is a signal.")

        messages = _conversation_messages(prompts, rules, state, rating="scary-pg")

        self.assertEqual(messages[0]["role"], "system")
        self.assertIn("Current session state", messages[0]["content"])
        self.assertIn("Hidden Circumstance: An investigation request came in.", messages[0]["content"])
        self.assertNotIn(
            {"role": "system", "content": "Danger Keyword 1/3: You hear the sound of a piano"},
            messages,
        )
        self.assertIn({"role": "user", "content": "Speculation 1: the piano is a signal."}, messages)

    def test_state_context_asks_for_remaining_setup_rolls_before_school_framing(self):
        from llm_trpg.cli import _session_state_context
        from llm_trpg.state import SessionState

        state = SessionState.new(session_id="abc", model="first-model")
        state.phase = "school_setup"
        state.hidden_circumstance = "A library request came in."

        context = _session_state_context(state)

        self.assertIn("Next GM duty: Ask for the remaining setup roll commands: /roll exterior, /roll history.", context)

    def test_state_context_highlights_active_danger_keyword(self):
        from llm_trpg.cli import _session_state_context
        from llm_trpg.state import DangerTurn, SessionState

        state = SessionState.new(session_id="abc", model="first-model")
        state.phase = "danger_keywords"
        state.danger_turns.append(
            DangerTurn(
                round_number=1,
                category="List: Danger Keywords - Japanese Ghost Stories",
                die_roll=6,
                keyword="6. The footsteps of an unseen something approach and pass by",
            )
        )

        context = _session_state_context(state)

        self.assertIn(
            "Active Danger Keyword awaiting Speculation: 1/3 6. The footsteps of an unseen something approach and pass by",
            context,
        )
        self.assertIn("Do not ask for a Speculation about any other trace.", context)

    def test_sanitizes_bare_gm_slash_command_replies(self):
        from llm_trpg.cli import _sanitize_gm_reply
        from llm_trpg.state import SessionState

        state = SessionState.new(session_id="abc", model="first-model")
        state.phase = "school_setup"
        state.hidden_circumstance = "A library request came in."

        reply = _sanitize_gm_reply("/roll history", state)

        self.assertEqual(reply, "Please run the remaining setup roll commands: `/roll exterior`, `/roll history`.")

    def test_sanitizer_appends_active_keyword_when_gm_misses_it(self):
        from llm_trpg.cli import _sanitize_gm_reply
        from llm_trpg.state import DangerTurn, SessionState

        state = SessionState.new(session_id="abc", model="first-model")
        state.phase = "danger_keywords"
        state.danger_turns.append(
            DangerTurn(
                round_number=3,
                category="List: Danger Keywords - Real-Deal Anomalies",
                die_roll=6,
                keyword="6. Scales from an unknown creature fall from above",
            )
        )

        reply = _sanitize_gm_reply("The hallway grows quiet. What do you do?", state)

        self.assertIn("Scales from an unknown creature fall from above", reply)
        self.assertIn("What does this trace mean?", reply)

    def test_finale_state_context_resolves_after_player_escape_attempt(self):
        from llm_trpg.cli import _session_state_context
        from llm_trpg.state import SessionState

        state = SessionState.new(session_id="abc", model="first-model")
        state.phase = "finale"
        state.record("rules", "Final Chapter started. Synthesize all Speculations into one scary PG phenomenon.")
        state.record("assistant", "The hallway becomes the Listening Staircase. How do you escape?")
        state.record("user", "I play back the recording and leave through the lit doorway.")

        context = _session_state_context(state)

        self.assertIn("Resolve the player's escape action and return them safely", context)

    def test_speculate_command_records_keyword_speculation_as_player_turn_and_triggers_gm(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            config_path = tmp_path / "config.toml"
            save_dir = tmp_path / "saves"
            config_path.write_text(
                "\n".join(
                    [
                        "[openai]",
                        f"host = '{self.host}'",
                        f"port = {self.port}",
                        "",
                        "[game]",
                        "rules_csv = 'kyukyu_kosha_en_jp_by_section.csv'",
                        f"save_dir = '{save_dir}'",
                    ]
                ),
                encoding="utf-8",
            )
            stdout = io.StringIO()
            stdin = io.StringIO(
                "\n".join(
                    [
                        "/draw random",
                        "/speculate the piano is a hallway signal",
                        "/quit",
                        "",
                    ]
                )
            )

            exit_code = main(
                ["play", "--config", str(config_path), "--session-id", "cli-speculate"],
                input_stream=stdin,
                output_stream=stdout,
            )

            session_path = save_dir / "cli-speculate.json"
            payload = json.loads(session_path.read_text(encoding="utf-8"))
            self.assertEqual(exit_code, 0)
            self.assertIn("Speculation 1/3 recorded", stdout.getvalue())
            self.assertEqual(payload["danger_turns"][0]["speculation"], "the piano is a hallway signal")
            self.assertEqual(
                [entry["role"] for entry in payload["transcript"]],
                ["assistant", "rules", "assistant", "user", "rules", "assistant"],
            )
            self.assertEqual(payload["transcript"][3]["content"], "Speculation 1: the piano is a hallway signal")


if __name__ == "__main__":
    unittest.main()
