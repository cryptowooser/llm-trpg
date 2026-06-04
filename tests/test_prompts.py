import tempfile
import unittest
from pathlib import Path

from llm_trpg.prompts import PromptBook


class PromptBookTests(unittest.TestCase):
    def test_loads_role_prompt_files_by_stem(self):
        with tempfile.TemporaryDirectory() as tmp:
            prompt_dir = Path(tmp)
            (prompt_dir / "core_gm.md").write_text("Guide play.", encoding="utf-8")
            (prompt_dir / "safety_guide.md").write_text("Respect lines.", encoding="utf-8")

            prompts = PromptBook.from_dir(prompt_dir)

        self.assertEqual(prompts.get("core_gm"), "Guide play.")
        self.assertEqual(prompts.get("safety_guide"), "Respect lines.")

    def test_builds_system_context_from_named_roles(self):
        with tempfile.TemporaryDirectory() as tmp:
            prompt_dir = Path(tmp)
            (prompt_dir / "core_gm.md").write_text("Guide play.", encoding="utf-8")
            (prompt_dir / "rules_arbiter.md").write_text("Do not invent rolls.", encoding="utf-8")

            prompts = PromptBook.from_dir(prompt_dir)
            context = prompts.combine(["core_gm", "rules_arbiter"])

        self.assertIn("Guide play.", context)
        self.assertIn("Do not invent rolls.", context)


if __name__ == "__main__":
    unittest.main()
