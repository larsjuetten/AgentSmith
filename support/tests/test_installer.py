"""Tests for overview, filtering, and installation behavior."""

import argparse
import json
from pathlib import Path

import pytest
from skillset_support.errors import SkillsetError, UsageError
from skillset_support.installer import (
    run_install_command,
    run_overview_command,
    select_skills,
)
from skillset_support.lockfile import load_lock


def _namespace(**values: object) -> argparse.Namespace:
    defaults: dict[str, object] = {
        "name": [],
        "category": [],
        "json": False,
        "target": None,
        "dry_run": False,
        "force": False,
    }
    defaults.update(values)
    return argparse.Namespace(**defaults)


def test_filter_semantics(repo_root: Path) -> None:
    """Use OR within dimensions and AND between dimensions."""
    lock = load_lock(repo_root / "skillset.lock")

    selected = select_skills(
        lock,
        ["^software-engineer$", "^cli-developer$"],
        [],
    )
    assert [skill.name for skill in selected] == ["cli-developer", "software-engineer"]

    selected = select_skills(lock, ["^devops-engineer$"], ["^code-reviews$"])
    assert [skill.name for skill in selected] == ["devops-engineer"]


def test_filters_report_no_match_and_invalid_regex(repo_root: Path) -> None:
    """Differentiate valid no-match filters from malformed expressions."""
    lock = load_lock(repo_root / "skillset.lock")
    with pytest.raises(SkillsetError, match="no locked skills match"):
        select_skills(lock, ["^missing$"], [])
    with pytest.raises(UsageError, match="invalid Python regular expression"):
        select_skills(lock, ["["], [])
    with pytest.raises(UsageError, match="must not be empty"):
        select_skills(lock, [""], [])


def test_overview_emits_filtered_json(
    repo_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Emit stable machine-readable output for selected skills."""
    result = run_overview_command(
        repo_root,
        _namespace(
            name=["^software-engineer$"],
            category=["^coding-python$"],
            json=True,
        ),
    )

    output = json.loads(capsys.readouterr().out)
    assert result == 0
    assert output["status"] == "current"
    assert [skill["name"] for skill in output["skills"]] == ["software-engineer"]
    assert output["categories"][0]["name"] == "coding-clean-code"


def test_overview_emits_human_output(
    repo_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Render the skill set version, categories, and skill details."""
    run_overview_command(
        repo_root, _namespace(name=["^software-engineer$"], category=[])
    )

    output = capsys.readouterr().out
    assert "Skill set: 0.7.1 (current)" in output
    assert "software-engineer 1.0.0" in output


def test_install_provisions_locked_references(repo_root: Path, tmp_path: Path) -> None:
    """Install only references resolved in the committed lock."""
    target = tmp_path / "target with spaces"
    namespace = _namespace(name=["^software-engineer$"], target=target)

    assert run_install_command(repo_root, namespace) == 0
    installed = target / "skills/software-engineer"
    references = target / "references"
    assert (installed / "SKILL.md").is_file()
    assert (references / "coding-python.md").is_file()
    assert (references / "python.md").is_file()
    assert (references / "markdown-style-guide.md").is_file()
    assert "./python.md" in (references / "coding-python.md").read_text()
    assert "../../references/coding-python.md" in (installed / "SKILL.md").read_text()

    index = (references / "coding-clean-code.md").read_text(encoding="utf-8")
    assert index.splitlines()[0] == "# `coding-clean-code` guidance"

    stale = references / "stale.md"
    stale.write_text("stale", encoding="utf-8")
    namespace.force = False
    run_install_command(repo_root, namespace)
    assert stale.exists()

    namespace.force = True
    run_install_command(repo_root, namespace)
    assert not stale.exists()


def test_install_references_rejects_invalid_target_types(
    repo_root: Path, tmp_path: Path
) -> None:
    """Fail fast when the shared references target is not a directory."""
    target = tmp_path / "target"
    target.mkdir()
    (target / "references").write_text("not a directory", encoding="utf-8")

    with pytest.raises(SkillsetError, match="references target"):
        run_install_command(
            repo_root, _namespace(name=["^software-engineer$"], target=target)
        )


def test_dry_run_creates_no_target(
    repo_root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Report installation without creating the target directory."""
    target = tmp_path / "target"
    namespace = _namespace(name=["^software-engineer$"], target=target, dry_run=True)

    run_install_command(repo_root, namespace)

    assert not target.exists()
    assert "would install software-engineer" in capsys.readouterr().out


def test_dry_run_prints_header_before_actions(
    repo_root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Print the dry-run header before any planned action."""
    target = tmp_path / "target"
    namespace = _namespace(name=["^software-engineer$"], target=target, dry_run=True)

    run_install_command(repo_root, namespace)

    lines = capsys.readouterr().out.splitlines()
    assert lines[:4] == [
        "Skill set: 0.7.1",
        f"Target:    {target}",
        "Mode:      dry-run",
        f"would install references -> {target / 'references'}",
    ]


def test_install_skips_existing_skill(
    repo_root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Preserve existing skill directories unless force is requested."""
    target = tmp_path / "target"
    namespace = _namespace(name=["^software-engineer$"], target=target)
    run_install_command(repo_root, namespace)

    run_install_command(repo_root, namespace)

    assert "skip  software-engineer" in capsys.readouterr().out


def test_install_rejects_symlinked_skill_destination(
    repo_root: Path, tmp_path: Path
) -> None:
    """Refuse to replace a skill destination that is a symlink, even with force."""
    pointee = tmp_path / "elsewhere"
    pointee.mkdir()
    (pointee / "keep.md").write_text("keep", encoding="utf-8")
    target = tmp_path / "target"
    (target / "skills").mkdir(parents=True)
    link = target / "skills/software-engineer"
    link.symlink_to(pointee, target_is_directory=True)
    namespace = _namespace(name=["^software-engineer$"], target=target, force=True)

    with pytest.raises(SkillsetError, match="skill target must not be a symlink"):
        run_install_command(repo_root, namespace)

    assert link.is_symlink()
    assert link.resolve() == pointee.resolve()
    assert [path.name for path in pointee.iterdir()] == ["keep.md"]
    assert (pointee / "keep.md").read_text(encoding="utf-8") == "keep"
    assert not list((target / "skills").glob(".software-engineer.*"))
