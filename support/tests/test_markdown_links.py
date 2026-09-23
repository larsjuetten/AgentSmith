"""Tests for local Markdown-link validation."""

from pathlib import Path

import pytest
from skillset_support.errors import SkillsetError
from skillset_support.markdown_links import broken_links, run_validate_links_command


def test_repository_markdown_links_are_valid(
    repo_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Accept all tracked repository Markdown links."""
    assert run_validate_links_command(repo_root) == 0
    assert "Markdown link validation passed" in capsys.readouterr().out


def test_broken_links_ignores_supported_exclusions(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Ignore external, anchored, fenced, and managed links."""
    document = tmp_path / "README.md"
    document.write_text(
        "[missing](missing.md)\n"
        "[web](https://example.com)\n"
        "[anchor](#section)\n"
        "```text\n[code](code.md)\n```\n"
        "<!-- BEGIN MANAGED CATEGORY REFERENCES -->\n"
        "[managed](managed.md)\n"
        "<!-- END MANAGED CATEGORY REFERENCES -->\n",
        encoding="utf-8",
    )

    errors = broken_links(tmp_path)

    assert len(errors) == 1
    assert "missing.md" in errors[0]
    with pytest.raises(SkillsetError, match="1 error"):
        run_validate_links_command(tmp_path)

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "missing.md" in captured.err
