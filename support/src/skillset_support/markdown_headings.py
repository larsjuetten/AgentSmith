"""Inspect and promote Markdown headings without rewriting code or prose."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from markdown_it import MarkdownIt

from .errors import SkillsetError

_CONTAINER_PREFIX = r"(?:[ \t]|>[ \t]?|(?:[-+*]|\d{1,9}[.)])[ \t]+)*"
_ATX = re.compile(rf"^({_CONTAINER_PREFIX})(#{{1,6}})(?=[ \t]|$)")
_PREFIX = re.compile(rf"^{_CONTAINER_PREFIX}")


@dataclass(frozen=True)
class Heading:
    """A parsed heading and its original line span."""

    level: int
    text: str
    start: int
    end: int
    markup: str
    depth: int


def headings(text: str) -> tuple[Heading, ...]:
    """Return actual Markdown headings, excluding examples and HTML blocks."""
    tokens = MarkdownIt("commonmark").parse(text)
    return tuple(
        Heading(
            level=int(token.tag[1:]),
            text=tokens[index + 1].content,
            start=token.map[0],
            end=token.map[1],
            markup=token.markup,
            depth=token.level,
        )
        for index, token in enumerate(tokens)
        if token.type == "heading_open" and token.map is not None
    )


def promote_profile(text: str, source: Path) -> tuple[str, str]:
    """Strip profile frontmatter and increment headings, returning title/body."""
    lines = text.splitlines()
    try:
        offset = lines.index("---", 1) + 1
    except ValueError as error:
        raise SkillsetError(f"{source}: missing profile frontmatter boundary") from error
    body = lines[offset:]
    parsed = headings("\n".join(body))
    if (
        not parsed
        or parsed[0].level != 1
        or parsed[0].depth != 0
        or sum(heading.level == 1 for heading in parsed) != 1
        or any(line.strip() for line in body[: parsed[0].start])
    ):
        raise SkillsetError(f"{source}: profile body must start with exactly one top-level H1")
    for heading in reversed(parsed):
        line_number = offset + heading.start + 1
        if heading.level == 6:
            raise SkillsetError(f"{source}:{line_number}: cannot promote H6 to H7; use at most H5")
        first = body[heading.start]
        if heading.markup.startswith("#"):
            match = _ATX.match(first)
            if match is None:
                raise SkillsetError(f"{source}:{line_number}: cannot locate Markdown heading marker")
            body[heading.start] = first[: match.start(2)] + "#" + first[match.start(2) :]
        else:
            prefix = _PREFIX.match(first)
            assert prefix is not None
            title = " ".join(heading.text.splitlines())
            body[heading.start : heading.end] = [f"{prefix.group()}{'#' * (heading.level + 1)} {title}"]
    return parsed[0].text, "\n".join(body).strip()
