from __future__ import annotations

import random

from .rules import BLOCKED_DANGER_SECTIONS, RuleBook
from .state import DangerTurn, SessionState


ONE_PLAYER_DANGER_KEYWORD_LIMIT = 3


class GameEngine:
    def __init__(
        self,
        rules: RuleBook,
        state: SessionState,
        *,
        rng: random.Random | None = None,
    ):
        self.rules = rules
        self.state = state
        self.rng = rng or random.Random()

    def available_danger_keyword_categories(self) -> list[str]:
        return self.rules.danger_keyword_sections(safety_filter=self.state.safety_filter)

    def danger_keywords_complete(self) -> bool:
        return len(self.state.danger_turns) >= ONE_PLAYER_DANGER_KEYWORD_LIMIT

    def draw_danger_keyword(self, category: str) -> DangerTurn:
        if self.danger_keywords_complete():
            raise RuntimeError("A one-player session draws exactly three Danger Keywords.")
        if self.state.safety_filter and category in BLOCKED_DANGER_SECTIONS:
            raise ValueError(f"{category} is blocked by the safety filter")
        if category not in self.available_danger_keyword_categories():
            raise ValueError(f"{category} is not an available Danger Keyword category")

        die_roll = self.rng.randint(1, 6)
        rows = self.rules.section(category).table_rows
        if die_roll > len(rows):
            raise RuntimeError(f"{category} has no row for die result {die_roll}")

        turn = DangerTurn(
            round_number=len(self.state.danger_turns) + 1,
            category=category,
            die_roll=die_roll,
            keyword=rows[die_roll - 1].text,
        )
        self.state.danger_turns.append(turn)
        return turn
