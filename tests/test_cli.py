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


if __name__ == "__main__":
    unittest.main()
