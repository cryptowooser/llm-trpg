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

    def test_records_speculation_on_current_danger_keyword(self):
        rules = RuleBook.from_csv(RULES_PATH)
        state = SessionState.new(session_id="abc", model="first-model")
        engine = GameEngine(rules, state, rng=random.Random(1))

        engine.draw_danger_keyword("List: Danger Keywords - Japanese Ghost Stories")
        engine.record_speculation("The music is a message route through the hallway.")

        self.assertEqual(
            state.danger_turns[0].speculation,
            "The music is a message route through the hallway.",
        )
        self.assertEqual(state.phase, "danger_keywords")

    def test_record_speculation_strips_redundant_speculation_prefix(self):
        rules = RuleBook.from_csv(RULES_PATH)
        state = SessionState.new(session_id="abc", model="first-model")
        engine = GameEngine(rules, state, rng=random.Random(1))

        engine.draw_danger_keyword("List: Danger Keywords - Japanese Ghost Stories")
        engine.record_speculation("Speculation 1: The bell is answering the old timetable.")

        self.assertEqual(state.danger_turns[0].speculation, "The bell is answering the old timetable.")

    def test_cannot_record_speculation_before_danger_keyword(self):
        rules = RuleBook.from_csv(RULES_PATH)
        state = SessionState.new(session_id="abc", model="first-model")
        engine = GameEngine(rules, state, rng=random.Random(1))

        with self.assertRaisesRegex(RuntimeError, "No active Danger Keyword"):
            engine.record_speculation("The mist is following the bell schedule.")

    def test_unknown_danger_keyword_category_is_unavailable(self):
        rules = RuleBook.from_csv(RULES_PATH)
        state = SessionState.new(session_id="abc", model="first-model", safety_filter=False)
        engine = GameEngine(rules, state, rng=random.Random(1))

        with self.assertRaisesRegex(ValueError, "not an available Danger Keyword category"):
            engine.draw_danger_keyword("List: Danger Keywords - Moonlit Rooftop")

    def test_rolls_setup_tables_locally_and_records_state(self):
        rules = RuleBook.from_csv(RULES_PATH)
        state = SessionState.new(session_id="abc", model="first-model")
        engine = GameEngine(rules, state, rng=random.Random(1))

        hidden = engine.roll_hidden_circumstance()
        exterior = engine.roll_old_school_exterior()
        history = engine.roll_old_school_history()

        self.assertEqual(hidden.die_roll, 2)
        self.assertEqual(exterior.die_roll, 5)
        self.assertEqual(history.die_roll, 1)
        self.assertEqual(state.hidden_circumstance, hidden.result)
        self.assertEqual(state.old_school_exterior, exterior.result)
        self.assertEqual(state.old_school_history, history.result)
        self.assertEqual(state.phase, "school_ready")

    def test_random_danger_keyword_category_stays_within_available_categories(self):
        rules = RuleBook.from_csv(RULES_PATH)
        state = SessionState.new(session_id="abc", model="first-model", safety_filter=True)
        engine = GameEngine(rules, state, rng=random.Random(3))

        for _ in range(3):
            turn = engine.draw_random_danger_keyword()

        self.assertIn(turn.category, engine.available_danger_keyword_categories())
        self.assertEqual(len(state.danger_turns), 3)
        self.assertEqual(state.phase, "finale_ready")

    def test_random_danger_keywords_do_not_repeat_exact_keywords_when_alternatives_exist(self):
        rules = RuleBook.from_csv(RULES_PATH)
        state = SessionState.new(session_id="abc", model="first-model", safety_filter=True)
        engine = GameEngine(rules, state, rng=random.Random(1101))

        engine.roll_hidden_circumstance()
        engine.roll_old_school_exterior()
        engine.roll_old_school_history()
        for _ in range(3):
            engine.draw_random_danger_keyword()

        keywords = [turn.keyword for turn in state.danger_turns]
        self.assertEqual(len(keywords), len(set(keywords)))


if __name__ == "__main__":
    unittest.main()
