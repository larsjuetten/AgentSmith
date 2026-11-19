"""Tests for consistent human-readable terminal styling."""

import json
from io import StringIO
from pathlib import Path
from typing import Literal

import pytest
from rich.console import Console
from rich.text import Text
from skillset_support.cli import build_parser, main, run
from skillset_support.lockfile import load_lock


@pytest.mark.parametrize("mode", ["terminal", "pipe", "no-color"])
def test_human_output_styles_and_streams(
    source_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    """Style all human command surfaces while preserving streams and literal text."""
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    if mode == "no-color":
        monkeypatch.setenv("NO_COLOR", "1")
    stdout, stderr = StringIO(), StringIO()

    def console(
        *, stderr: bool = False, highlight: bool = False, color_system: Literal["auto"] | None = "auto"
    ) -> Console:
        return Console(
            file=streams[stderr],
            highlight=highlight,
            force_terminal=mode != "pipe",
            color_system=color_system,
            width=20,
        )

    streams = {False: stdout, True: stderr}
    monkeypatch.setattr("skillset_support.output.Console", console)
    monkeypatch.setattr("skillset_support.cli.repository_root", lambda: source_repo)
    version = load_lock(source_repo / "skillset.lock").skillset_version
    target = tmp_path / "[bold]literal[/bold]"
    target.mkdir(parents=True)
    skills = ["install", "skills", "--name", "^cli-developer$", "--target", str(target)]
    profiles = [
        "install",
        "profiles",
        "--name",
        "code",
        "--target",
        str(target),
        "--skills-target",
        str(tmp_path / "missing"),
    ]
    assert run([*skills, "--dry-run"], source_repo) == 0
    assert run(skills, source_repo) == 0
    assert run(skills, source_repo) == 0
    assert run([*profiles, "--dry-run"], source_repo) == 0
    assert run(profiles, source_repo) == 0
    assert main(profiles) == 1
    assert main(["unknown"]) == 2
    with pytest.raises(SystemExit) as exit_info:
        main(["--help"])
    assert exit_info.value.code == 0
    assert run(["overview"], source_repo) == 0
    assert run(["validate"], source_repo) == 0
    assert run(["validate-links"], source_repo) == 0
    assert run(["lock", "--check"], source_repo) == 0
    assert run(["lock", "--version", "1.0.0"], source_repo) == 0

    out, err = stdout.getvalue(), stderr.getvalue()
    plain_out, plain_err = Text.from_ansi(out).plain, Text.from_ansi(err).plain
    assert str(target) in plain_out
    assert f"Skill set: {version}" in plain_out
    assert "would install cli-developer" in plain_out
    assert "install cli-developer" in plain_out
    assert "skip  cli-developer" in plain_out
    assert "would create profiles source-code" in plain_out
    assert "create profiles source-code" in plain_out
    assert "usage: skillset" in plain_out
    assert "validation passed" in plain_out
    assert "Markdown link validation passed." in plain_out
    assert "skillset.lock is valid and current." in plain_out
    assert "Updated skillset.lock" in plain_out
    assert "warning: required skill(s)" in plain_err
    assert "error:" in plain_err
    assert "warning:" not in plain_out
    assert "error:" not in plain_out
    if mode == "terminal":
        assert "\x1b[1;34mSkill set:" in out
        assert "\x1b[36mwould install" in out
        assert "\x1b[32minstall cli-developer" in out
        assert "\x1b[33mskip " in out
        assert "\x1b[33mwarning:" in err
        assert "\x1b[1;31merror:" in err
    else:
        assert "\x1b" not in out + err


def test_json_and_content_remain_unstyled(
    repo_root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Never format JSON or the literal contents shown after a preview header."""
    monkeypatch.setenv("FORCE_COLOR", "1")
    assert run(["overview", "--json"], repo_root) == 0
    output = capsys.readouterr().out
    assert "\x1b" not in output
    assert json.loads(output)["skills"]
    assert (
        run(
            ["install", "skills", "--name", "^cli-developer$", "--target", str(tmp_path), "--dry-run", "--content"],
            repo_root,
        )
        == 0
    )
    output = capsys.readouterr().out
    assert (repo_root / "skills-src/cli-developer/SKILL.md").read_text(encoding="utf-8") in output


def test_help_can_write_to_custom_stream() -> None:
    """Preserve argparse's custom help stream API."""
    stream = StringIO()
    build_parser().print_help(stream)
    assert stream.getvalue().startswith("usage: skillset")
    assert "\x1b" not in stream.getvalue()
