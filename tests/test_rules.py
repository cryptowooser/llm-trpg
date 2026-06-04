import unittest
from pathlib import Path

from llm_trpg.rules import RuleBook


RULES_PATH = Path("kyukyu_kosha_en_jp_by_section.csv")


class RuleBookTests(unittest.TestCase):
    def test_loads_bom_csv_and_groups_sections(self):
        rules = RuleBook.from_csv(RULES_PATH)

        self.assertEqual(len(rules.entries), 253)
        self.assertIn("Chapter 2: Into the Old School Building", rules.section_titles())
        self.assertEqual(
            rules.section("List: Hidden Circumstances").table_rows[0].text,
            "1. Came for some reason. You had not intended to come, and even if invited, you planned to refuse. Yet somehow you ended up here. Could it be that something called you...?",
        )

    def test_english_context_omits_japanese_source_text(self):
        rules = RuleBook.from_csv(RULES_PATH)

        context = rules.english_context(["Chapter 2: Into the Old School Building"])

        self.assertIn("From here on, the game proceeds", context)
        self.assertNotIn("ここから先", context)

    def test_safety_filtered_danger_lists_exclude_little_sexy_category(self):
        rules = RuleBook.from_csv(RULES_PATH)

        filtered = rules.danger_keyword_sections(safety_filter=True)
        full = rules.danger_keyword_sections(safety_filter=False)

        self.assertNotIn("List: Danger Keywords - A Little Sexy", filtered)
        self.assertIn("List: Danger Keywords - A Little Sexy", full)
        self.assertIn("List: Danger Keywords - Japanese Ghost Stories", filtered)


if __name__ == "__main__":
    unittest.main()
