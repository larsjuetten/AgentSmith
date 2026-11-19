"""Parse the repository's constrained first YAML frontmatter block."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .errors import SkillsetError

_KEY = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
_BLOCK_SCALAR = re.compile(r"[>|](?:[+-][1-9]?|[1-9][+-]?)?")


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

    def keys(self, *, metadata: bool = False) -> frozenset[str]:
        """Return every scalar and list key of the top level or the metadata block."""
        scalars = self.metadata_scalars if metadata else self.top_scalars
        lists = self.metadata_lists if metadata else self.top_lists
        return frozenset(scalars) | frozenset(lists)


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
        raise SkillsetError(f"{path}: missing or unclosed first YAML frontmatter block") from error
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
    metadata_seen = False

    while index < len(lines):
        line = lines[index]
        number = index + 2
        if not line.strip():
            index += 1
            continue
        if in_metadata and not line.startswith(" "):
            in_metadata = False

        indent = "  " if in_metadata else ""
        key, separator, value = line[len(indent) :].partition(":")
        if not line.startswith(indent) or not separator or not _KEY.fullmatch(key) or value[:1] not in ("", " "):
            raise SkillsetError(f"{path}:{number}: unsupported frontmatter line: {line.strip()[:60]!r}")
        value = value.strip()

        if not in_metadata and key == "metadata":
            if value or metadata_seen:
                raise SkillsetError(f"{path}:{number}: metadata must appear once as a mapping")
            in_metadata = metadata_seen = True
            index += 1
            continue

        scalar_values = metadata_scalars if in_metadata else top_scalars
        list_values = metadata_lists if in_metadata else top_lists
        if key in scalar_values or key in list_values:
            raise SkillsetError(f"{path}:{number}: duplicate frontmatter key '{key}'")
        if value == "[]":
            list_values[key] = ()
            index += 1
            continue
        if value:
            if _BLOCK_SCALAR.fullmatch(value):
                raise SkillsetError(
                    f"{path}:{number}: block scalars are not supported for '{key}'; use a single-line quoted string"
                )
            scalar_values[key] = _strip_quotes(value)
            index += 1
            continue

        list_indent = "    - " if in_metadata else "  - "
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
