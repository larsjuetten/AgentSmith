"""Tests for public command dispatch and exit statuses."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest
from skillset_support.cli import main, normalize_legacy_args, run
from skillset_support.errors import UsageError
from skillset_support.lockfile import load_lock


def test_legacy_option_only_invocation_defaults_to_install(
    repo_root: Path, tmp_path: Path
) -> None:
    """Keep the migration alias for the former installer CLI."""
    assert normalize_legacy_args([]) == []
    assert normalize_legacy_args(["--name", "example"]) == [
        "install",
        "--name",
        "example",
    ]
    assert normalize_legacy_args(["--help"]) == ["--help"]
    assert normalize_legacy_args(["-h"]) == ["-h"]
    assert normalize_legacy_args(["overview"]) == ["overview"]
    assert normalize_legacy_args(["instal"]) == ["instal"]
    assert (
        run(
            [
                "--name",
                "^backlog-builder$",
                "--target",
                str(tmp_path),
            ],
            repo_root,
        )
        == 0
    )
    assert (tmp_path / "skills/backlog-builder/SKILL.md").is_file()


def test_missing_command_exits_two_and_shows_help(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Require a command instead of installing every skill by default."""
    assert main([]) == 2
    error = capsys.readouterr().err
    assert "the following arguments are required: command" in error
    assert "usage: skillset" in error


def test_usage_errors_exit_two(capsys: pytest.CaptureFixture[str]) -> None:
    """Map malformed command-line arguments to status two."""
    assert main(["instal"]) == 2
    assert "invalid choice: 'instal'" in capsys.readouterr().err

    assert main(["install", "unknown"]) == 2
    assert "unrecognized arguments" in capsys.readouterr().err

    assert main(["overview", "--name", "["]) == 2
    assert "invalid Python regular expression" in capsys.readouterr().err

    assert main(["install", "--target="]) == 2
    assert "target must not be empty" in capsys.readouterr().err

    assert main(["profiles"]) == 2
    error = capsys.readouterr().err
    assert "the following arguments are required: command" in error
    assert "usage: skillset profiles" in error
    assert "Show locked profiles." in error

    assert main(["profiles", "install", "--target", "/tmp"]) == 2
    error = capsys.readouterr().err
    assert "required: --name" in error
    assert error.startswith("usage: skillset profiles install")

    arguments = ["profiles", "install", "--name", "x", "--target", "/tmp"]
    assert main([*arguments, "--merge", "--overwrite"]) == 2
    assert "not allowed with argument --merge" in capsys.readouterr().err


def test_expected_command_failure_exits_one(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Map catalog and selection failures to status one."""
    assert main(["overview", "--name", "^missing$"]) == 1
    assert "no locked skills match" in capsys.readouterr().err


def test_lock_rejects_check_with_version(repo_root: Path) -> None:
    """Reject incompatible lock options without modifying the lock."""
    with pytest.raises(UsageError, match="--check cannot be combined"):
        run(["lock", "--check", "--version", "4.0.0"], repo_root)


def test_validate_command(repo_root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Validate source metadata and report the locked skill count."""
    assert run(["validate"], repo_root) == 0
    assert "validation passed for 9 skill(s)" in capsys.readouterr().out


def test_dispatches_all_read_only_commands(
    repo_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Dispatch lock, overview, install preview, and link validation."""
    assert run(["lock", "--check"], repo_root) == 0
    assert run(["overview", "--name", "^cli-developer$"], repo_root) == 0
    assert run(["install", "--name", "^cli-developer$", "--dry-run"], repo_root) == 0
    assert run(["validate-links"], repo_root) == 0
    assert run(["profiles", "overview", "--name", "^docs$"], repo_root) == 0
    output = capsys.readouterr().out
    assert "skillset.lock is valid and current" in output
    assert "cli-developer" in output
    assert "Markdown link validation passed" in output
    assert "docs 1.0.0" in output


def test_dispatches_profiles_install(
    repo_root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Install a profile through the public command."""
    arguments = ["profiles", "install", "--name", "^docs$", "--target", str(tmp_path)]
    assert run([*arguments, "--skills-target", str(tmp_path)], repo_root) == 0
    assert (tmp_path / "AGENTS.md").is_file()
    assert main(arguments) == 1
    assert "--overwrite" in capsys.readouterr().err


def test_lock_command_writes_requested_version(repo_root: Path, tmp_path: Path) -> None:
    """Generate a requested version and increment it atomically."""
    for name in ("skills-src", "references-src", "profiles-src"):
        shutil.copytree(repo_root / name, tmp_path / name)
    shutil.copy2(repo_root / "skillset.lock", tmp_path / "skillset.lock")

    assert run(["lock", "--version", "3.2.1"], tmp_path) == 0
    assert load_lock(tmp_path / "skillset.lock").skillset_version == "3.2.1"
    assert run(["lock", "--bump", "patch"], tmp_path) == 0
    assert load_lock(tmp_path / "skillset.lock").skillset_version == "3.2.2"


def test_executable_runs_outside_repository(repo_root: Path) -> None:
    """Bootstrap support/src regardless of the current working directory."""
    executable = repo_root / "support/bin/skillset"
    result = subprocess.run(
        [str(executable), "overview", "--name=^software-engineer$", "--json"],
        cwd=Path("/tmp"),
        check=False,
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": ""},
    )

    assert result.returncode == 0
    assert '"name": "software-engineer"' in result.stdout
