import tempfile
import unittest
from pathlib import Path

from llm_trpg.config import load_config


class ConfigTests(unittest.TestCase):
    def test_defaults_use_local_openai_compatible_endpoint_without_model(self):
        config = load_config(None)

        self.assertEqual(config.openai.base_url, "http://127.0.0.1:8000/v1")
        self.assertIsNone(config.openai.model)
        self.assertEqual(config.game.language, "en")
        self.assertTrue(config.game.safety_filter)
        self.assertEqual(config.game.rating, "scary-pg")
        self.assertTrue(config.game.auto_save)

    def test_toml_can_override_port_model_and_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text(
                "\n".join(
                    [
                        "[openai]",
                        "host = '0.0.0.0'",
                        "port = 9001",
                        "model = 'local-model'",
                        "",
                        "[game]",
                        "rules_csv = 'rules.csv'",
                        "save_dir = 'state'",
                        "safety_filter = false",
                    ]
                ),
                encoding="utf-8",
            )

            config = load_config(path)

        self.assertEqual(config.openai.base_url, "http://0.0.0.0:9001/v1")
        self.assertEqual(config.openai.model, "local-model")
        self.assertEqual(config.game.rules_csv, Path("rules.csv"))
        self.assertEqual(config.game.save_dir, Path("state"))
        self.assertFalse(config.game.safety_filter)


if __name__ == "__main__":
    unittest.main()
