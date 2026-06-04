import unittest
from pathlib import Path

from llm_trpg.rules import RuleBook


RULES_PATH = Path("kyukyu_kosha_en_jp_by_section.csv")


class RuleBookTests(unittest.TestCase):
    def test_loads_bom_csv_and_groups_sections(self):
        rules = RuleBook.from_csv(RULES_PATH)

        self.assertEqual(len(rules.entries), 246)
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

    def test_gamebook_uses_approved_family_friendly_danger_keyword_categories(self):
        rules = RuleBook.from_csv(RULES_PATH)

        expected = [
            "List: Danger Keywords - Japanese Ghost Stories",
            "List: Danger Keywords - Overseas Ghost Stories",
            "List: Danger Keywords - Real-Deal Anomalies",
            "List: Danger Keywords - Something Strange",
            "List: Danger Keywords - Building",
            "List: Danger Keywords - Original",
        ]

        self.assertEqual(rules.danger_keyword_sections(safety_filter=True), expected)
        self.assertEqual(rules.danger_keyword_sections(safety_filter=False), expected)


if __name__ == "__main__":
    unittest.main()
