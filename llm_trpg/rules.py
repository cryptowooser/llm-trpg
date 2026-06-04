from __future__ import annotations

import csv
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


BLOCKED_DANGER_SECTIONS = {"List: Danger Keywords - A Little Sexy"}


@dataclass(frozen=True)
class RuleEntry:
    entry_id: str
    page: str
    section_order: str
    section_en: str
    section_jp: str
    entry_type: str
    text: str
    jp_source: str


@dataclass(frozen=True)
class RuleSection:
    order: str
    title: str
    title_jp: str
    entries: tuple[RuleEntry, ...]

    @property
    def table_rows(self) -> list[RuleEntry]:
        return [entry for entry in self.entries if entry.entry_type == "table_row"]

    def english_text(self) -> str:
        lines = []
        for entry in self.entries:
            if entry.text:
                lines.append(entry.text)
        return "\n".join(lines)


@dataclass(frozen=True)
class RuleBook:
    entries: tuple[RuleEntry, ...]
    sections: OrderedDict[str, RuleSection]

    @classmethod
    def from_csv(cls, path: str | Path) -> "RuleBook":
        with Path(path).open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            entries = tuple(
                RuleEntry(
                    entry_id=row["entry_id"],
                    page=row["page"],
                    section_order=row["section_order"],
                    section_en=row["section_en"],
                    section_jp=row["section_jp"],
                    entry_type=row["entry_type"],
                    text=row["en_translation"],
                    jp_source=row["jp_source"],
                )
                for row in reader
            )

        grouped: OrderedDict[str, list[RuleEntry]] = OrderedDict()
        for entry in entries:
            grouped.setdefault(entry.section_en, []).append(entry)

        sections: OrderedDict[str, RuleSection] = OrderedDict()
        for title, section_entries in grouped.items():
            first = section_entries[0]
            sections[title] = RuleSection(
                order=first.section_order,
                title=title,
                title_jp=first.section_jp,
                entries=tuple(section_entries),
            )
        return cls(entries=entries, sections=sections)

    def section(self, title: str) -> RuleSection:
        try:
            return self.sections[title]
        except KeyError as exc:
            raise KeyError(f"Unknown rules section: {title}") from exc

    def section_titles(self) -> list[str]:
        return list(self.sections.keys())

    def english_context(self, section_titles: Iterable[str] | None = None) -> str:
        titles = list(section_titles) if section_titles is not None else self.section_titles()
        chunks = []
        for title in titles:
            section = self.section(title)
            chunks.append(f"## {section.title}\n{section.english_text()}")
        return "\n\n".join(chunks)

    def danger_keyword_sections(self, *, safety_filter: bool) -> list[str]:
        titles = [
            title
            for title in self.sections
            if title.startswith("List: Danger Keywords")
        ]
        if safety_filter:
            titles = [title for title in titles if title not in BLOCKED_DANGER_SECTIONS]
        return titles
