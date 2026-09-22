"""Parse the repository's constrained first YAML frontmatter block."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .errors import SkillsetError


@dataclass(frozen=True)
class Frontmatter:
    """Scalar and list values supported by repository metadata."""

    top_scalars: dict[str, str]
    top_lists: dict[str, tuple[str, ...]]
    metadata_scalars: dict[str, str]
    metadata_lists: dict[str, tuple[str, ...]]

    def scalar(self, key: str, *, metadata: bool = False) -> str:
        """Return a scalar value or an empty string when absent."""
        values = self.metadata_scalars if metadata else self.top_scalars
        return values.get(key, "")

    def items(self, key: str, *, metadata: bool = False) -> tuple[str, ...]:
        """Return a list value or an empty tuple when absent."""
        values = self.metadata_lists if metadata else self.top_lists
        return values.get(key, ())


def _strip_quotes(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value


def _frontmatter_lines(path: Path) -> list[str]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise SkillsetError(f"{path}: cannot read file: {error}") from error
    if not lines or lines[0] != "---":
        raise SkillsetError(f"{path}: missing or unclosed first YAML frontmatter block")
    try:
        closing_index = lines.index("---", 1)
    except ValueError as error:
        raise SkillsetError(
            f"{path}: missing or unclosed first YAML frontmatter block"
        ) from error
    block = lines[1:closing_index]
    if any("\t" in line for line in block):
        raise SkillsetError(f"{path}: tabs are not allowed in frontmatter")
    if any(re.match(r"^(?: {1}| {3})[^ ]", line) for line in block):
        raise SkillsetError(f"{path}: unsupported frontmatter indentation")
    return block


def parse_frontmatter(path: Path) -> Frontmatter:
    """Parse scalar and sequence values from the first frontmatter block."""
    top_scalars: dict[str, str] = {}
    top_lists: dict[str, tuple[str, ...]] = {}
    metadata_scalars: dict[str, str] = {}
    metadata_lists: dict[str, tuple[str, ...]] = {}
    lines = _frontmatter_lines(path)
    index = 0
    in_metadata = False

    while index < len(lines):
        line = lines[index]
        if line == "metadata:":
            in_metadata = True
            index += 1
            continue
        if in_metadata and line and not line.startswith(" "):
            in_metadata = False

        indent = "  " if in_metadata else ""
        list_indent = "    - " if in_metadata else "  - "
        if not line.startswith(indent) or ":" not in line[len(indent) :]:
            index += 1
            continue

        key, value = line[len(indent) :].split(":", 1)
        if not key or " " in key:
            index += 1
            continue
        value = value.lstrip()
        scalar_values = metadata_scalars if in_metadata else top_scalars
        list_values = metadata_lists if in_metadata else top_lists
        if value:
            scalar_values[key] = _strip_quotes(value)
            index += 1
            continue

        items: list[str] = []
        index += 1
        while index < len(lines) and lines[index].startswith(list_indent):
            items.append(_strip_quotes(lines[index][len(list_indent) :]))
            index += 1
        list_values[key] = tuple(items)

    return Frontmatter(
        top_scalars=top_scalars,
        top_lists=top_lists,
        metadata_scalars=metadata_scalars,
        metadata_lists=metadata_lists,
    )
