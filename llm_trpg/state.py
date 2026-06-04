from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class TranscriptEntry:
    role: str
    content: str


@dataclass
class DangerTurn:
    round_number: int
    category: str
    die_roll: int
    keyword: str
    speculation: str | None = None


@dataclass
class SessionState:
    session_id: str
    model: str
    phase: str = "setup"
    language: str = "en"
    safety_filter: bool = True
    player_name: str = ""
    character_name: str = ""
    safety_lines: list[str] = field(default_factory=list)
    transcript: list[TranscriptEntry] = field(default_factory=list)
    hidden_circumstance: str | None = None
    old_school_exterior: str | None = None
    old_school_history: str | None = None
    danger_turns: list[DangerTurn] = field(default_factory=list)
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)

    @classmethod
    def new(
        cls,
        *,
        session_id: str,
        model: str,
        language: str = "en",
        safety_filter: bool = True,
    ) -> "SessionState":
        return cls(
            session_id=session_id,
            model=model,
            language=language,
            safety_filter=safety_filter,
        )

    def record(self, role: str, content: str) -> None:
        self.transcript.append(TranscriptEntry(role=role, content=content))
        self.updated_at = _now()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "SessionState":
        data = dict(payload)
        data["transcript"] = [
            item if isinstance(item, TranscriptEntry) else TranscriptEntry(**item)
            for item in data.get("transcript", [])
        ]
        data["danger_turns"] = [
            item if isinstance(item, DangerTurn) else DangerTurn(**item)
            for item in data.get("danger_turns", [])
        ]
        return cls(**data)


def save_session(state: SessionState, path: str | Path) -> None:
    save_path = Path(path)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    save_path.write_text(
        json.dumps(state.to_dict(), ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def load_session(path: str | Path) -> SessionState:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Session file {path} did not contain a JSON object")
    return SessionState.from_dict(payload)
