from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PromptBook:
    prompts: dict[str, str]

    @classmethod
    def from_dir(cls, path: str | Path) -> "PromptBook":
        prompt_dir = Path(path)
        prompts = {}
        if prompt_dir.exists():
            for file_path in sorted(prompt_dir.glob("*.md")):
                prompts[file_path.stem] = file_path.read_text(encoding="utf-8").strip()
        return cls(prompts=prompts)

    def get(self, name: str) -> str:
        try:
            return self.prompts[name]
        except KeyError as exc:
            raise KeyError(f"Unknown prompt role: {name}") from exc

    def combine(self, names: list[str]) -> str:
        chunks = []
        for name in names:
            chunks.append(f"# {name}\n{self.get(name)}")
        return "\n\n".join(chunks)
