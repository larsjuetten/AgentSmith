"""Tests for constrained frontmatter parsing."""

from pathlib import Path

import pytest
from skillset_support.errors import SkillsetError
from skillset_support.frontmatter import parse_frontmatter


def test_parser_reads_only_first_frontmatter(repo_root: Path) -> None:
    """Ignore frontmatter examples in a skill body."""
    metadata = parse_frontmatter(repo_root / "skills-src/software-engineer/SKILL.md")

    assert metadata.scalar("name") == "software-engineer"
    assert metadata.scalar("version", metadata=True) == "1.0.1"
    assert metadata.items("reference-categories", metadata=True) == (
        "code-reviews",
        "coding-clean-code",
        "coding-golang",
        "coding-python",
        "coding-shell-scripts",
        "git-commits",
        "write-markdown",
    )


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("# Missing\n", "missing or unclosed"),
        ("---\nname: value\n", "missing or unclosed"),
        ("---\n\tname: value\n---\n", "tabs are not allowed"),
        ("---\n name: value\n---\n", "unsupported frontmatter indentation"),
    ],
)
def test_parser_rejects_invalid_blocks(tmp_path: Path, content: str, message: str) -> None:
    """Reject malformed or unsupported first frontmatter blocks."""
    path = tmp_path / "document.md"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(SkillsetError, match=message):
        parse_frontmatter(path)


def test_parser_strips_matching_quotes(tmp_path: Path) -> None:
    """Strip matching single and double quotes from supported values."""
    path = tmp_path / "document.md"
    path.write_text(
        "---\nname: 'quoted'\ncategories:\n  - \"development\"\n---\n",
        encoding="utf-8",
    )

    metadata = parse_frontmatter(path)

    assert metadata.scalar("name") == "quoted"
    assert metadata.items("categories") == ("development",)
