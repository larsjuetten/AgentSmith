"""Validate local destinations in repository Markdown links."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote

from .errors import SkillsetError

LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
EXTERNAL_SCHEMES = ("http://", "https://", "mailto:", "tel:")


def _normalize_target(raw_target: str) -> str:
    target = raw_target
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1]
    for separator in (' "', " '"):
        target = target.split(separator, 1)[0]
    return unquote(target)


def broken_links(root: Path) -> tuple[str, ...]:
    """Return diagnostics for broken local links in repository Markdown files."""
    errors: list[str] = []
    for path in sorted(root.rglob("*.md")):
        relative_parts = path.relative_to(root).parts
        if ".git" in relative_parts or ".context" in relative_parts:
            continue
        in_code = False
        in_managed_references = False
        for line_number, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            if line == "<!-- BEGIN MANAGED CATEGORY REFERENCES -->":
                in_managed_references = True
                continue
            if line == "<!-- END MANAGED CATEGORY REFERENCES -->":
                in_managed_references = False
                continue
            if in_managed_references:
                continue
            if line.startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for match in LINK.finditer(line):
                target = _normalize_target(match.group(1))
                if (
                    not target
                    or target.startswith("#")
                    or target.startswith(EXTERNAL_SCHEMES)
                ):
                    continue
                link_path = target.split("#", 1)[0]
                if not link_path:
                    continue
                resolved = (
                    root / link_path.lstrip("/")
                    if link_path.startswith("/")
                    else path.parent / link_path
                )
                if not resolved.exists():
                    errors.append(
                        f"ERROR: Broken link in {path.relative_to(root)}:"
                        f"{line_number} -> {target}"
                    )
    return tuple(errors)


def run_validate_links_command(root: Path) -> int:
    """Validate Markdown links and report all broken destinations."""
    errors = broken_links(root)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        raise SkillsetError(
            f"Markdown link validation failed with {len(errors)} error(s)."
        )
    print("Markdown link validation passed.")
    return 0
