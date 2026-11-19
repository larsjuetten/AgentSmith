"""Tests for constrained frontmatter parsing."""

import re
from pathlib import Path

import pytest
from skillset_support.errors import SkillsetError
from skillset_support.frontmatter import parse_frontmatter


def test_parser_reads_only_first_frontmatter(repo_root: Path) -> None:
    """Ignore frontmatter examples in a skill body."""
    path = repo_root / "skills-src/software-engineer/SKILL.md"
    first_version = re.search(r'^  version: "([^"]+)"', path.read_text(encoding="utf-8"), re.MULTILINE)
    assert first_version
    metadata = parse_frontmatter(path)

    assert metadata.scalar("name") == "software-engineer"
    assert metadata.scalar("version", metadata=True) == first_version.group(1)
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


def test_parser_recognizes_explicit_empty_lists(tmp_path: Path) -> None:
    """Keep empty sequences distinct from quoted scalar lookalikes."""
    path = tmp_path / "document.md"
    path.write_text(
        "---\ncategories: []\nquoted: \"[]\"\nmetadata:\n  domain: []\n  quoted: '[]'\n---\n",
        encoding="utf-8",
    )

    metadata = parse_frontmatter(path)

    assert metadata.top_lists == {"categories": ()}
    assert metadata.metadata_lists == {"domain": ()}
    assert metadata.top_scalars == {"quoted": "[]"}
    assert metadata.metadata_scalars == {"quoted": "[]"}


@pytest.mark.parametrize("indicator", [">", "|", ">-", "|+", ">2", "|-1", ">+2"])
def test_parser_rejects_block_scalars(tmp_path: Path, indicator: str) -> None:
    """Fail on a folded or literal scalar instead of reading its indicator as the value."""
    path = tmp_path / "document.md"
    path.write_text(f"---\nname: value\ndescription: {indicator}\n  Several lines.\n---\n", encoding="utf-8")

    with pytest.raises(SkillsetError, match=r"document\.md:3: block scalars are not supported for 'description'"):
        parse_frontmatter(path)


@pytest.mark.parametrize("quoted", ['">"', "'|'", ">text"])
def test_parser_keeps_scalars_that_only_resemble_block_indicators(tmp_path: Path, quoted: str) -> None:
    """Accept quoted or longer values that merely start with an indicator character."""
    path = tmp_path / "document.md"
    path.write_text(f"---\ndescription: {quoted}\n---\n", encoding="utf-8")

    assert parse_frontmatter(path).scalar("description") == quoted.strip("\"'")


@pytest.mark.parametrize(
    ("block", "line"),
    [
        ("name: value\njust text\n", 3),
        ("name: value\nbad key: value\n", 3),
        ("name: value\nname:value\n", 3),
        ("name: value\n  - stray item\n", 3),
        ("metadata:\n  version: '1'\n  - stray item\n", 4),
        ("metadata:\n    deeper: value\n", 3),
        ("metadata: inline\n", 2),
    ],
)
def test_parser_rejects_lines_it_cannot_read(tmp_path: Path, block: str, line: int) -> None:
    """Report the file and line of anything outside the supported subset instead of skipping it."""
    path = tmp_path / "document.md"
    path.write_text(f"---\n{block}---\n", encoding="utf-8")

    with pytest.raises(SkillsetError, match=rf"document\.md:{line}: "):
        parse_frontmatter(path)


@pytest.mark.parametrize(
    "block",
    [
        "name: first\nname: second\n",
        "categories:\n  - a\ncategories:\n  - b\n",
        "name: first\nname:\n  - b\n",
        "metadata:\n  version: '1'\n  version: '2'\n",
        "metadata:\n  version: '1'\nmetadata:\n  other: value\n",
        "categories: []\ncategories:\n  - a\n",
        "metadata:\n  domain: []\n  domain: 'value'\n",
    ],
)
def test_parser_rejects_duplicate_keys(tmp_path: Path, block: str) -> None:
    """Fail instead of letting the last occurrence of a key win silently."""
    path = tmp_path / "document.md"
    path.write_text(f"---\n{block}---\n", encoding="utf-8")

    with pytest.raises(SkillsetError, match="duplicate frontmatter key|metadata must appear once"):
        parse_frontmatter(path)


def test_parser_accepts_blank_lines_and_reports_keys(tmp_path: Path) -> None:
    """Ignore blank lines and expose the keys of each scope for later validation."""
    path = tmp_path / "document.md"
    path.write_text(
        "---\nname: value\n\nlist:\n  - one\nmetadata:\n  version: '1'\n\n  tags:\n    - two\n---\n",
        encoding="utf-8",
    )

    metadata = parse_frontmatter(path)

    assert metadata.keys() == {"name", "list"}
    assert metadata.keys(metadata=True) == {"version", "tags"}
    assert metadata.items("tags", metadata=True) == ("two",)
