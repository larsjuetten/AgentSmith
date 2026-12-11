"""Tests for read-only file previews and optional content and diffs."""

import difflib
from functools import partial
from io import StringIO
from pathlib import Path

import pytest
from rich.console import Console
from rich.text import Text
from skillset_support.cli import main, run
from skillset_support.errors import SkillsetError
from skillset_support.lockfile import load_lock
from skillset_support.preview import preview_copy, preview_file, preview_removals


@pytest.mark.parametrize("flags", [[], ["--content"], ["--diff"], ["--content", "-diff"]])
def test_skill_preview_lists_every_locked_file(
    repo_root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], flags: list[str]
) -> None:
    """Preview exactly the installed bundle without creating even the target."""
    target = tmp_path / "target with spaces"
    arguments = ["install", "skills", "--name", "^cli-developer$", "--target", str(target)]
    assert run([*arguments, "--dry-run", *flags], repo_root) == 0
    output = capsys.readouterr().out
    skill = next(skill for skill in load_lock(repo_root / "skillset.lock").skills if skill.name == "cli-developer")
    for file in (*skill.files, *skill.references):
        destination = target / "skills" / skill.name / file.target
        assert f"would copy file {repo_root / file.source} -> {destination}" in output
        if "--content" in flags:
            assert (repo_root / file.source).read_text(encoding="utf-8") in output
        if "--diff" in flags or "-diff" in flags:
            assert f"--- /dev/null\n+++ {destination}\n" in output
    assert ("--- content:" in output) is ("--content" in flags)
    assert ("@@ " in output) is ("--diff" in flags or "-diff" in flags)
    assert not target.exists()


def test_force_preview_shows_overwrites_and_all_removals(
    repo_root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Force previews include stale and legacy files, but preserve all bytes."""
    arguments = ["install", "skills", "--name", "^cli-developer$", "--target", str(tmp_path)]
    assert run(arguments, repo_root) == 0
    skill = tmp_path / "skills/cli-developer"
    destination = skill / "SKILL.md"
    destination.write_text("local edits\n", encoding="utf-8")
    stale = skill / "stale.md"
    stale.write_text("stale\n", encoding="utf-8")
    legacy = tmp_path / "references/old.md"
    legacy.parent.mkdir()
    legacy.write_text("legacy\n", encoding="utf-8")
    before = {path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()}
    capsys.readouterr()

    assert run([*arguments, "--dry-run", "--content", "--diff"], repo_root) == 0
    skipped = capsys.readouterr().out
    assert "skip  cli-developer" in skipped
    assert "would overwrite file" not in skipped
    assert "--- content:" not in skipped

    assert run([*arguments, "--dry-run", "--force", "--content", "--diff"], repo_root) == 0
    output = capsys.readouterr().out
    assert f"would overwrite file {repo_root / 'skills-src/cli-developer/SKILL.md'} -> {destination}" in output
    assert "-local edits\n" in output
    assert f"would remove file {stale}" in output
    assert f"would remove file {legacy}" in output
    assert "-stale\n" in output
    assert "-legacy\n" in output
    assert "no content changes" in output
    assert before == {path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()}


@pytest.mark.parametrize("overwrite", [False, True])
def test_profile_preview_matches_real_render_and_includes_required_skills(
    repo_root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], overwrite: bool
) -> None:
    """Preview the exact rendered document and all missing required skill files."""
    destination = tmp_path / "AGENTS.md"
    if overwrite:
        destination.write_text("# Personal instructions\n", encoding="utf-8")
    arguments = [
        "install",
        "profiles",
        "--name",
        "^test$",
        "--target",
        str(tmp_path),
        "--with-skills",
        "--skills-target",
        str(tmp_path / "agents"),
        "--parallel-skills",
    ]
    if overwrite:
        arguments.append("--overwrite")
    assert run([*arguments, "--dry-run", "--content", "-diff"], repo_root) == 0
    output = capsys.readouterr().out
    action = "overwrite" if overwrite else "create"
    assert f"would {action} file {destination}" in output
    assert f"--- content: {destination} ---" in output
    assert "would copy file" in output
    assert str(tmp_path / "agents/skills/test-engineer/SKILL.md") in output
    assert "+## Skill Collaboration\n" in output
    if overwrite:
        assert "-# Personal instructions\n" in output
        assert destination.read_text(encoding="utf-8") == "# Personal instructions\n"
    else:
        assert not destination.exists()
    assert not (tmp_path / "agents").exists()
    assert run(arguments, repo_root) == 0
    assert destination.read_text(encoding="utf-8") in output


@pytest.mark.parametrize("kind", ["skills", "profiles"])
@pytest.mark.parametrize("flag", ["--content", "--diff", "-diff"])
def test_preview_details_require_dry_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], kind: str, flag: str
) -> None:
    """Do not accidentally deploy when a preview detail flag is supplied alone."""
    arguments = ["install", kind, "--name", "^test$", "--target", str(tmp_path), flag]
    assert main(arguments) == 2
    assert "require --dry-run" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("flags", [[], ["--content"], ["--diff"], ["--content", "--diff"]])
def test_existing_profile_preview_does_not_require_overwrite(
    repo_root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], flags: list[str]
) -> None:
    """Preview existing instructions without authorizing any deployment writes."""
    destination = tmp_path / "AGENTS.md"
    original = b"# Personal instructions\n"
    destination.write_bytes(original)
    destination.chmod(0o600)
    before = destination.stat()
    arguments = [
        "install",
        "profiles",
        "--name",
        "code",
        "--target",
        str(tmp_path),
        "--with-skills",
        "--skills-target",
        str(tmp_path / "agents"),
    ]

    assert run([*arguments, "--dry-run", *flags], repo_root) == 0
    output = capsys.readouterr().out
    assert f"would overwrite file {destination}" in output
    if "--content" in flags:
        assert "# Agent Instructions\n" in output
    if "--diff" in flags:
        assert "-# Personal instructions\n" in output
        assert "+# Agent Instructions\n" in output
    assert destination.read_bytes() == original
    assert destination.stat().st_mtime_ns == before.st_mtime_ns
    assert destination.stat().st_mode == before.st_mode
    assert not (tmp_path / "agents").exists()

    with pytest.raises(SkillsetError, match="already exists; rerun with --overwrite"):
        run(arguments, repo_root)
    assert destination.read_bytes() == original
    assert not (tmp_path / "agents").exists()


@pytest.mark.parametrize("kind", ["skills", "profiles"])
def test_preview_help(kind: str, capsys: pytest.CaptureFixture[str]) -> None:
    """Document detail flags on both install commands."""
    with pytest.raises(SystemExit) as error:
        main(["install", kind, "--help"])
    assert error.value.code == 0
    output = capsys.readouterr().out
    assert "--content" in output
    assert "--diff, -diff" in output
    assert "requires --dry-run" in output


def test_binary_preview(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Report binary content explicitly instead of crashing or decoding lossily."""
    destination = tmp_path / "asset"
    preview_file(destination, b"\xff", content=True, diff=True)
    output = capsys.readouterr().out
    assert "binary content (1 bytes)" in output
    assert "binary files differ" in output
    assert not destination.exists()


def test_diff_preserves_missing_final_newlines(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Keep unified diff output usable for text without a trailing newline."""
    destination = tmp_path / "file"
    destination.write_bytes(b"old")
    preview_file(destination, b"new", diff=True)
    output = capsys.readouterr().out
    assert "-old\n\\ No newline at end of file\n+new\n\\ No newline at end of file\n" in output


@pytest.mark.parametrize("mode", ["terminal", "pipe", "no-color"])
def test_diff_colors_preserve_text(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mode: str) -> None:
    """Color terminals only, without interpreting markup or wrapping diff lines."""
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    if mode == "no-color":
        monkeypatch.setenv("NO_COLOR", "1")
    output = StringIO()
    monkeypatch.setattr(
        "skillset_support.output.Console",
        partial(Console, file=output, force_terminal=mode != "pipe", color_system="standard", width=20),
    )
    destination = tmp_path / "file"
    original = "context\n--old [bold]literal[/bold]\n" + "long context " * 10 + "\n"
    proposed = "context\n++new [red]literal[/red]\n" + "long context " * 10 + "\n"
    destination.write_text(original, encoding="utf-8")
    preview_file(destination, proposed.encode("utf-8"), diff=True)
    rendered = output.getvalue()
    expected = "".join(
        difflib.unified_diff(
            original.splitlines(keepends=True),
            proposed.splitlines(keepends=True),
            fromfile=str(destination),
            tofile=str(destination),
        )
    )
    plain = Text.from_ansi(rendered).plain
    if rendered.endswith("\n"):
        plain += "\n"
    assert plain == f"would overwrite file {destination}\n{expected}"
    if mode == "terminal":
        assert f"\x1b[1m--- {destination}" in rendered
        assert f"\x1b[1m+++ {destination}" in rendered
        assert "\x1b[36m@@ " in rendered
        assert "\x1b[31m---old [bold]literal[/bold]" in rendered
        assert "\x1b[32m+++new [red]literal[/red]" in rendered
    else:
        assert "\x1b" not in rendered


def test_removal_preview_does_not_follow_symlinks(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """List links as removals without exposing content from their targets."""
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret").write_text("private\n", encoding="utf-8")
    tree = tmp_path / "tree"
    tree.mkdir()
    (tree / "directory-link").symlink_to(outside, target_is_directory=True)
    (tree / "file-link").symlink_to(outside / "secret")
    preview_removals(tree, diff=True)
    output = capsys.readouterr().out
    assert "would remove file" in output
    assert "directory-link" in output
    assert "file-link" in output
    assert "diff unavailable" in output
    assert "private" not in output
    assert "secret" not in output


def test_non_regular_diff_is_explicit(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Do not try reading directories as files."""
    preview_file(tmp_path, b"new", diff=True)
    assert "diff unavailable" in capsys.readouterr().out


def test_preview_reports_read_and_walk_errors(tmp_path: Path) -> None:
    """Wrap filesystem failures in the repository's actionable error type."""
    with pytest.raises(SkillsetError, match="cannot preview"):
        preview_copy(tmp_path / "missing", tmp_path / "target", content=True, diff=False)
    regular_file = tmp_path / "regular"
    regular_file.touch()
    with pytest.raises(SkillsetError, match="cannot preview removals"):
        preview_removals(regular_file)
