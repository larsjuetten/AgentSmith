"""Tests for public command dispatch and exit statuses."""

import json
import os
import shutil
import subprocess
from functools import partial
from io import StringIO
from pathlib import Path

import pytest
from rich.console import Console
from skillset_support.catalog import DEFAULT_PROFILE_TEMPLATE
from skillset_support.cli import main, run
from skillset_support.errors import UsageError
from skillset_support.frontmatter import Frontmatter
from skillset_support.lockfile import load_lock


def test_install_skills_installs_selection(repo_root: Path, tmp_path: Path) -> None:
    """Install filtered skills through the install subcommand."""
    arguments = ["install", "skills", "--name", "^backlog-builder$"]
    assert run([*arguments, "--target", str(tmp_path)], repo_root) == 0
    assert (tmp_path / "skills/backlog-builder/SKILL.md").is_file()


def test_install_profiles_merge_dispatch(repo_root: Path, tmp_path: Path) -> None:
    """Expose merge through the public parser and preserve local instructions."""
    destination = tmp_path / "AGENTS.md"
    destination.write_text("# Local\n", encoding="utf-8")
    arguments = ["install", "profiles", "--name", "^test$", "--target", str(tmp_path), "--merge"]
    assert run(arguments, repo_root) == 0
    merged = destination.read_text(encoding="utf-8")
    assert merged.startswith("# Local\n\n<!-- BEGIN SKILLSET PROFILES -->\n")
    assert run(arguments, repo_root) == 0
    assert destination.read_text(encoding="utf-8") == merged


def test_install_without_subcommand_exits_two_and_shows_help(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Require an explicit install kind instead of installing everything."""
    assert main(["install"]) == 2
    error = capsys.readouterr().err
    assert "the following arguments are required: command" in error
    assert "usage: skillset install" in error
    assert "Install locked skill bundles." in error
    assert "Install matching profiles as one AGENTS.md." in error


def test_removed_legacy_forms_are_rejected(capsys: pytest.CaptureFixture[str]) -> None:
    """Reject the former profiles group and option-only invocation."""
    assert main(["profiles", "overview"]) == 2
    assert "invalid choice: 'profiles'" in capsys.readouterr().err

    assert main(["--name", "example"]) == 2
    assert main(["install", "--name", "example"]) == 2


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

    assert main(["install", "skills", "unknown"]) == 2
    assert "unrecognized arguments" in capsys.readouterr().err

    assert main(["overview", "skills", "--name", "["]) == 2
    assert "invalid Python regular expression" in capsys.readouterr().err

    assert main(["overview", "profiles", "--skill", "["]) == 2
    assert "invalid Python regular expression" in capsys.readouterr().err

    assert main(["overview", "--name", "x"]) == 2
    assert "invalid choice: 'x'" in capsys.readouterr().err

    assert main(["install", "skills", "--target="]) == 2
    assert "target must not be empty" in capsys.readouterr().err

    assert main(["install", "profiles", "--target", "/tmp"]) == 2
    error = capsys.readouterr().err
    assert "required: --name" in error
    assert error.startswith("usage: skillset install profiles")

    arguments = ["install", "profiles", "--name", "x", "--target", "/tmp"]
    assert main([*arguments, "--merge", "--overwrite"]) == 2
    assert "not allowed with argument --" in capsys.readouterr().err
    assert main([*arguments, "--parallel-skills", "--no-parallel-skills"]) == 2
    assert "not allowed with argument --parallel-skills" in capsys.readouterr().err


def test_expected_command_failure_exits_one(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Map catalog and selection failures to status one."""
    assert main(["overview", "skills", "--name", "^missing$"]) == 1
    assert "no locked skills match" in capsys.readouterr().err

    assert main(["overview", "profiles", "--skill", "^missing$"]) == 1
    assert "no locked profiles match" in capsys.readouterr().err


def test_lock_rejects_check_with_version(repo_root: Path) -> None:
    """Reject incompatible lock options without modifying the lock."""
    with pytest.raises(UsageError, match="--check cannot be combined"):
        run(["lock", "--check", "--version", "4.0.0"], repo_root)


def test_validate_command(
    repo_root: Path,
    capsys: pytest.CaptureFixture[str],
    skill_sources: dict[str, Frontmatter],
    profile_sources: dict[str, Frontmatter],
) -> None:
    """Validate source metadata and report the locked skill count."""
    assert run(["validate"], repo_root) == 0
    expected = f"passed for {len(skill_sources)} skill(s) and {len(profile_sources)} profile(s)."
    assert expected in capsys.readouterr().out


def test_dispatches_all_read_only_commands(
    repo_root: Path, capsys: pytest.CaptureFixture[str], profile_sources: dict[str, Frontmatter]
) -> None:
    """Dispatch lock, overview, install preview, and link validation."""
    assert run(["lock", "--check"], repo_root) == 0
    assert run(["overview", "skills", "--name", "^cli-developer$"], repo_root) == 0
    arguments = ["install", "skills", "--name", "^cli-developer$", "--dry-run"]
    assert run(arguments, repo_root) == 0
    assert run(["validate-links"], repo_root) == 0
    assert run(["overview", "profiles", "--name", "^docs$"], repo_root) == 0
    output = capsys.readouterr().out
    assert "skillset.lock is valid and current" in output
    assert "cli-developer" in output
    assert "Markdown link validation passed" in output
    assert f"docs {profile_sources['docs'].scalar('version', metadata=True)}" in output


def test_overview_without_subcommand_shows_skills_and_profiles(
    repo_root: Path,
    capsys: pytest.CaptureFixture[str],
    skill_sources: dict[str, Frontmatter],
    profile_sources: dict[str, Frontmatter],
) -> None:
    """Show the whole catalog once, as text or as one JSON document."""
    assert run(["overview"], repo_root) == 0
    output = capsys.readouterr().out
    assert output.count("Skill set:") == 1
    assert "Skills:" in output
    assert "Profiles:" in output
    assert "test-engineer" in output
    assert f"  docs {profile_sources['docs'].scalar('version', metadata=True)}" in output

    assert run(["overview", "--json"], repo_root) == 0
    value = json.loads(capsys.readouterr().out)
    assert value["status"] == "current"
    assert value["categories"]
    assert len(value["skills"]) == len(skill_sources)
    assert [profile["name"] for profile in value["profiles"]] == sorted(profile_sources)


def test_overview_subcommands_filter_and_emit_json(
    repo_root: Path, capsys: pytest.CaptureFixture[str], profile_sources: dict[str, Frontmatter]
) -> None:
    """Limit the overview to one kind and honor --json at either level."""
    arguments = ["overview", "profiles", "--skill", "^test-engineer$", "--json"]
    assert run(arguments, repo_root) == 0
    value = json.loads(capsys.readouterr().out)
    expected = [
        name for name, meta in sorted(profile_sources.items()) if "test-engineer" in meta.items("skills", metadata=True)
    ]
    assert [profile["name"] for profile in value["profiles"]] == expected
    assert "skills" not in value

    arguments = ["overview", "--json", "skills", "--category", "^coding-python$"]
    assert run(arguments, repo_root) == 0
    value = json.loads(capsys.readouterr().out)
    assert value["skills"]
    assert "profiles" not in value


@pytest.mark.parametrize("arguments", [["overview"], ["overview", "profiles"]])
def test_profile_overview_uses_terminal_colors(
    repo_root: Path,
    monkeypatch: pytest.MonkeyPatch,
    arguments: list[str],
    profile_sources: dict[str, Frontmatter],
) -> None:
    """Color profile headers, names, versions, and skill labels in both views."""
    output = StringIO()
    monkeypatch.setattr(
        "skillset_support.profiles.create_console",
        partial(Console, file=output, force_terminal=True, color_system="standard", no_color=False, width=2000),
    )
    assert run(arguments, repo_root) == 0
    text = output.getvalue()
    assert "\x1b[1;34mProfiles\x1b[0m" in text
    docs_version = profile_sources["docs"].scalar("version", metadata=True)
    assert f"\x1b[1;32mdocs\x1b[0m \x1b[36m{docs_version}\x1b[0m" in text
    assert "\x1b[1;35mskills\x1b[0m" in text
    if arguments == ["overview", "profiles"]:
        assert "\x1b[1;34mSkill set\x1b[0m" in text
    else:
        assert "Skill set" not in text


@pytest.mark.parametrize("arguments", [["overview", "--json"], ["overview", "profiles", "--json"]])
def test_profile_json_has_no_terminal_formatting(
    repo_root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    arguments: list[str],
    profile_sources: dict[str, Frontmatter],
) -> None:
    """Keep machine-readable output clean even when terminal colors are forced."""
    monkeypatch.setenv("FORCE_COLOR", "1")
    assert run(arguments, repo_root) == 0
    output = capsys.readouterr().out
    assert "\x1b" not in output
    assert [profile["name"] for profile in json.loads(output)["profiles"]] == sorted(profile_sources)


def test_dispatches_profiles_install(repo_root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Install a profile through the public command."""
    arguments = ["install", "profiles", "--name", "^docs$", "--target", str(tmp_path)]
    assert run([*arguments, "--skills-target", str(tmp_path)], repo_root) == 0
    assert (tmp_path / "AGENTS.md").is_file()
    assert main(arguments) == 1
    assert "--overwrite" in capsys.readouterr().err


def test_lock_command_writes_requested_version(repo_root: Path, tmp_path: Path) -> None:
    """Generate a requested version and increment it atomically."""
    for name in ("skills-src", "references-src", "scripts-src", "profiles-src"):
        shutil.copytree(repo_root / name, tmp_path / name)
    templates = Path(DEFAULT_PROFILE_TEMPLATE).parent
    shutil.copytree(repo_root / templates, tmp_path / templates)
    shutil.copy2(repo_root / "skillset.lock", tmp_path / "skillset.lock")

    assert run(["lock", "--version", "3.2.1"], tmp_path) == 0
    assert load_lock(tmp_path / "skillset.lock").skillset_version == "3.2.1"
    assert run(["lock", "--bump", "patch"], tmp_path) == 0
    assert load_lock(tmp_path / "skillset.lock").skillset_version == "3.2.2"


def test_executable_runs_outside_repository(repo_root: Path) -> None:
    """Bootstrap support/src regardless of the current working directory."""
    executable = repo_root / "support/bin/skillset"
    result = subprocess.run(
        [str(executable), "overview", "skills", "--name=^software-engineer$", "--json"],
        cwd=Path("/tmp"),
        check=False,
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": ""},
    )

    assert result.returncode == 0
    assert '"name": "software-engineer"' in result.stdout


@pytest.mark.parametrize(
    ("flags", "parallel"),
    [([], False), (["--parallel-skills"], True), (["--no-parallel-skills"], False)],
)
def test_profile_collaboration_switches(repo_root: Path, tmp_path: Path, flags: list[str], parallel: bool) -> None:
    """Parse each documented collaboration mode through the public CLI."""
    arguments = [
        "install",
        "profiles",
        "--name",
        "^(source-code|test)$",
        "--target",
        str(tmp_path),
        "--skills-target",
        str(tmp_path / "skills-target"),
    ]
    assert run([*arguments, *flags], repo_root) == 0
    assert ("## Skill Collaboration" in (tmp_path / "AGENTS.md").read_text(encoding="utf-8")) is parallel


def test_profile_dry_run_overwrite_preserves_both_targets(repo_root: Path, tmp_path: Path) -> None:
    """Preview overwrite and skill installation without changing either target."""
    destination = tmp_path / "AGENTS.md"
    destination.write_text("# Own instructions\n", encoding="utf-8")
    skills_target = tmp_path / "skills-target"
    arguments = [
        "install",
        "profiles",
        "--name",
        "^(test|source-code)$",
        "--target",
        str(tmp_path),
        "--skills-target",
        str(skills_target),
        "--with-skills",
        "--dry-run",
        "--overwrite",
        "--parallel-skills",
    ]
    assert run(arguments, repo_root) == 0
    assert destination.read_text(encoding="utf-8") == "# Own instructions\n"
    assert not skills_target.exists()


def test_profile_skills_target_precedence(repo_root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Use the environment target unless the explicit skill target overrides it."""
    environment = tmp_path / "environment"
    explicit = tmp_path / "explicit"
    monkeypatch.setenv("SKILLSET_TARGET_DIR", str(environment))
    arguments = ["install", "profiles", "--name", "^test$", "--target", str(tmp_path), "--with-skills"]
    assert run([*arguments, "--skills-target", str(explicit)], repo_root) == 0
    assert (explicit / "skills/test-engineer/SKILL.md").is_file()
    assert not environment.exists()
    assert run([*arguments, "--overwrite"], repo_root) == 0
    assert (environment / "skills/test-engineer/SKILL.md").is_file()
