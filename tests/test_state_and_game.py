import random
import tempfile
import unittest
from pathlib import Path

from llm_trpg.game import GameEngine
from llm_trpg.rules import RuleBook
from llm_trpg.state import SessionState, load_session, save_session


RULES_PATH = Path("kyukyu_kosha_en_jp_by_section.csv")


class StateAndGameTests(unittest.TestCase):
    def test_session_round_trips_as_json(self):
        state = SessionState.new(session_id="abc", model="first-model")
        state.character_name = "Mika"
        state.safety_lines.append("camel crickets")
        state.record("user", "I look around.")

        with tempfile.TemporaryDirectory() as tmp:
            save_path = Path(tmp) / "session.json"
            save_session(state, save_path)
            loaded = load_session(save_path)

        self.assertEqual(loaded.session_id, "abc")
        self.assertEqual(loaded.model, "first-model")
        self.assertEqual(loaded.character_name, "Mika")
        self.assertEqual(loaded.safety_lines, ["camel crickets"])
        self.assertEqual(loaded.transcript[0].content, "I look around.")

    def test_one_player_game_draws_three_danger_keywords_one_at_a_time(self):
        rules = RuleBook.from_csv(RULES_PATH)
        state = SessionState.new(session_id="abc", model="first-model")
        engine = GameEngine(rules, state, rng=random.Random(1))

        first = engine.draw_danger_keyword("List: Danger Keywords - Japanese Ghost Stories")
        second = engine.draw_danger_keyword("List: Danger Keywords - Overseas Ghost Stories")
        third = engine.draw_danger_keyword("List: Danger Keywords - Building")

        self.assertEqual([turn.round_number for turn in state.danger_turns], [1, 2, 3])
        self.assertTrue(engine.danger_keywords_complete())
        self.assertIn(first.keyword, [row.text for row in rules.section("List: Danger Keywords - Japanese Ghost Stories").table_rows])
        self.assertNotEqual(second.keyword, third.keyword)

        with self.assertRaisesRegex(RuntimeError, "three Danger Keywords"):
            engine.draw_danger_keyword("List: Danger Keywords - Building")

    def test_safety_filter_blocks_little_sexy_keyword_category(self):
        rules = RuleBook.from_csv(RULES_PATH)
        state = SessionState.new(session_id="abc", model="first-model", safety_filter=True)
        engine = GameEngine(rules, state, rng=random.Random(1))

        with self.assertRaisesRegex(ValueError, "blocked by the safety filter"):
            engine.draw_danger_keyword("List: Danger Keywords - A Little Sexy")


if __name__ == "__main__":
    unittest.main()
