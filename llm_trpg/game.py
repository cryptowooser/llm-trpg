from __future__ import annotations

import random
import re
from dataclasses import dataclass

from .rules import BLOCKED_DANGER_SECTIONS, RuleBook
from .state import DangerTurn, SessionState


ONE_PLAYER_DANGER_KEYWORD_LIMIT = 3


@dataclass(frozen=True)
class TableRoll:
    label: str
    section: str
    die_roll: int
    result: str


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

    def record_speculation(self, text: str) -> DangerTurn:
        speculation = _normalize_speculation(text)
        if not speculation:
            raise ValueError("Speculation cannot be blank")

        active_turn = next((turn for turn in reversed(self.state.danger_turns) if not turn.speculation), None)
        if active_turn is None:
            raise RuntimeError("No active Danger Keyword needs a Speculation.")

        active_turn.speculation = speculation
        self.state.phase = "finale_ready" if self.danger_keywords_complete() else "danger_keywords"
        return active_turn

    def roll_hidden_circumstance(self) -> TableRoll:
        roll = self._roll_table("Hidden Circumstance", "List: Hidden Circumstances")
        self.state.hidden_circumstance = roll.result
        self._advance_school_setup_phase()
        return roll

    def roll_old_school_exterior(self) -> TableRoll:
        roll = self._roll_table("Old School Exterior", "List: Old School Building Exterior")
        self.state.old_school_exterior = roll.result
        self._advance_school_setup_phase()
        return roll

    def roll_old_school_history(self) -> TableRoll:
        roll = self._roll_table("Old School History", "List: Old School Building with a History?")
        self.state.old_school_history = roll.result
        self._advance_school_setup_phase()
        return roll

    def draw_random_danger_keyword(self) -> DangerTurn:
        categories = self.available_danger_keyword_categories()
        if not categories:
            raise RuntimeError("No Danger Keyword categories are available")
        used_keywords = {turn.keyword for turn in self.state.danger_turns}
        candidates: list[tuple[str, int, str]] = []
        for category in categories:
            for index, row in enumerate(self.rules.section(category).table_rows, start=1):
                if row.text not in used_keywords:
                    candidates.append((category, index, row.text))
        if not candidates:
            raise RuntimeError("No unused Danger Keywords are available")

        category, die_roll, keyword = self.rng.choice(candidates)
        return self._record_danger_keyword(category, die_roll, keyword)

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

        return self._record_danger_keyword(category, die_roll, rows[die_roll - 1].text)

    def _record_danger_keyword(self, category: str, die_roll: int, keyword: str) -> DangerTurn:
        turn = DangerTurn(
            round_number=len(self.state.danger_turns) + 1,
            category=category,
            die_roll=die_roll,
            keyword=keyword,
        )
        self.state.danger_turns.append(turn)
        self.state.phase = "finale_ready" if self.danger_keywords_complete() else "danger_keywords"
        return turn

    def _roll_table(self, label: str, section_title: str) -> TableRoll:
        die_roll = self.rng.randint(1, 6)
        rows = self.rules.section(section_title).table_rows
        if die_roll > len(rows):
            raise RuntimeError(f"{section_title} has no row for die result {die_roll}")
        return TableRoll(
            label=label,
            section=section_title,
            die_roll=die_roll,
            result=rows[die_roll - 1].text,
        )

    def _advance_school_setup_phase(self) -> None:
        if self.state.hidden_circumstance and self.state.old_school_exterior and self.state.old_school_history:
            self.state.phase = "school_ready"
        else:
            self.state.phase = "school_setup"


def _normalize_speculation(text: str) -> str:
    speculation = text.strip()
    return re.sub(r"^speculation(?:\s+\d+)?\s*:\s*", "", speculation, flags=re.IGNORECASE).strip()
