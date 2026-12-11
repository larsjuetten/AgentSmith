"""Tests for overview, filtering, and installation behavior."""

import argparse
import dataclasses
import json
import re
from pathlib import Path

import pytest
from skillset_support.errors import SkillsetError, UsageError
from skillset_support.frontmatter import Frontmatter
from skillset_support.installer import (
    overview,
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
        "content": False,
        "diff": False,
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


def test_category_filter_matches_script_categories(repo_root: Path) -> None:
    """Find a skill by a script category even when it has no matching reference category."""
    lock = load_lock(repo_root / "skillset.lock")
    skill = next(skill for skill in lock.skills if skill.name == "manage-jira-stories")
    script_only = dataclasses.replace(skill, categories=())
    lock = dataclasses.replace(lock, skills=(script_only,))

    assert select_skills(lock, [], ["^gitlab-cli$"]) == (script_only,)
    assert overview(lock, (script_only,))["skills"][0]["scriptCategories"] == ["gitlab-cli"]


def test_category_filter_matches_skill_domains(repo_root: Path, skill_sources: dict[str, Frontmatter]) -> None:
    """Select skills by a matching domain when discovering their categories."""
    lock = load_lock(repo_root / "skillset.lock")

    selected = select_skills(lock, [], ["engin"])

    expected = [
        name
        for name, metadata in sorted(skill_sources.items())
        if any("engin" in domain for domain in metadata.items("domain", metadata=True))
    ]
    assert expected
    assert [skill.name for skill in selected] == expected


def test_engineering_domain_combines_specialties(repo_root: Path) -> None:
    """Select engineering skills without including other domains."""
    lock = load_lock(repo_root / "skillset.lock")

    selected = select_skills(lock, [], ["^engineering$"])

    assert [skill.name for skill in selected] == [
        "borg-assimilate",
        "cli-developer",
        "context-usage",
        "devops-engineer",
        "security-reviewer",
        "software-engineer",
        "test-engineer",
    ]
    with pytest.raises(SkillsetError, match="no locked skills match"):
        select_skills(lock, [], ["^quality-assurance$"])


def test_skill_without_categories_has_empty_overview_lists(repo_root: Path) -> None:
    """Do not invent categories or references for name selection or overview JSON."""
    lock = load_lock(repo_root / "skillset.lock")
    name = "^context-usage$"
    selected = select_skills(lock, [name], [])

    assert selected[0] in select_skills(lock, [], [])
    assert overview(lock, selected) == {
        "lockVersion": lock.lock_version,
        "skillsetVersion": lock.skillset_version,
        "status": "current",
        "categories": [],
        "skills": [
            {
                "name": selected[0].name,
                "version": selected[0].version,
                "description": selected[0].description,
                "domains": ["engineering"],
                "categories": [],
                "scriptCategories": [],
                "references": [],
            }
        ],
    }
    with pytest.raises(SkillsetError, match="no locked skills match"):
        select_skills(lock, [name], ["^architecture$"])


def test_filters_report_no_match_and_invalid_regex(repo_root: Path) -> None:
    """Differentiate valid no-match filters from malformed expressions."""
    lock = load_lock(repo_root / "skillset.lock")
    with pytest.raises(SkillsetError, match="no locked skills match"):
        select_skills(lock, ["^missing$"], [])
    with pytest.raises(UsageError, match="invalid Python regular expression"):
        select_skills(lock, ["["], [])
    with pytest.raises(UsageError, match="must not be empty"):
        select_skills(lock, [""], [])


def test_overview_emits_filtered_json(repo_root: Path, capsys: pytest.CaptureFixture[str]) -> None:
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
    repo_root: Path, capsys: pytest.CaptureFixture[str], skill_sources: dict[str, Frontmatter]
) -> None:
    """Render the skill set version, categories, and skill details."""
    run_overview_command(repo_root, _namespace(name=["^software-engineer$"], category=[]))

    output = capsys.readouterr().out
    version = skill_sources["software-engineer"].scalar("version", metadata=True)
    assert f"Skill set: {load_lock(repo_root / 'skillset.lock').skillset_version} (current)" in output
    assert f"software-engineer {version}" in output


def test_install_copies_shared_scripts_to_each_matching_skill(repo_root: Path, tmp_path: Path) -> None:
    """Install independent copies from the same locked scripts without affecting other skills."""
    namespace = _namespace(category=["^gitlab-cli$"], target=tmp_path)
    assert run_install_command(repo_root, namespace) == 0

    skills = tmp_path / "skills"
    expected_names = {
        "create-gitlab-merge-request-discussion",
        "resolve-gitlab-merge-request-discussion",
        "manage-jira-stories",
    }
    assert {item.name for item in skills.iterdir()} == expected_names
    for skill in expected_names:
        for source in (repo_root / "scripts-src/gitlab-cli").iterdir():
            assert (skills / skill / "scripts" / source.name).read_bytes() == source.read_bytes()
        assert (skills / skill / "references/gitlab-cli.md").is_file()

    local_script = skills / "create-gitlab-merge-request-discussion/scripts/lookup-mr.sh"
    local_script.write_text("local improvement\n", encoding="utf-8")
    assert run_install_command(repo_root, namespace) == 0
    assert local_script.read_text(encoding="utf-8") == "local improvement\n"
    assert (skills / "resolve-gitlab-merge-request-discussion/scripts/lookup-mr.sh").read_bytes() == (
        repo_root / "scripts-src/gitlab-cli/lookup-mr.sh"
    ).read_bytes()


def test_install_provisions_locked_references(repo_root: Path, tmp_path: Path) -> None:
    """Install references flat into the skill's own references directory."""
    target = tmp_path / "target with spaces"
    namespace = _namespace(name=["^software-engineer$"], target=target)

    assert run_install_command(repo_root, namespace) == 0
    installed = target / "skills/software-engineer"
    references = installed / "references"
    assert (installed / "SKILL.md").is_file()
    assert (references / "python.md").is_file()
    assert (references / "clean-code.md").is_file()
    assert (references / "code-smells.md").is_file()
    assert (references / "markdown-style-guide.md").is_file()
    assert not (references / "coding-python").exists()
    assert not (target / "references").exists()

    skill_content = (installed / "SKILL.md").read_text(encoding="utf-8")
    start = "<!-- BEGIN MANAGED CATEGORY REFERENCES -->"
    end = "<!-- END MANAGED CATEGORY REFERENCES -->"
    category_references = skill_content.split(start, 1)[1].split(end, 1)[0]
    linked_references = set(re.findall(r"\]\((references/[^)]+)\)", category_references))
    expected_references = {f"references/{path.name}" for path in references.glob("*.md")}
    assert linked_references == expected_references
    assert all((installed / reference).is_file() for reference in linked_references)

    stale = references / "stale.md"
    stale.write_text("stale", encoding="utf-8")
    namespace.force = False
    run_install_command(repo_root, namespace)
    assert stale.exists()

    namespace.force = True
    run_install_command(repo_root, namespace)
    assert not stale.exists()


def test_install_commit_series_includes_commit_guidance(repo_root: Path, tmp_path: Path) -> None:
    """Install the commit-series skill with its category reference."""
    target = tmp_path / "target"
    namespace = _namespace(name=["^commit-series$"], target=target)

    assert run_install_command(repo_root, namespace) == 0
    installed = target / "skills/commit-series"
    assert (installed / "SKILL.md").is_file()
    guidance = installed / "references/conventional-commits.md"
    assert "Conventional Commit Guidelines" in guidance.read_text(encoding="utf-8")


def test_legacy_shared_references_removed_only_with_force(
    repo_root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Keep a legacy shared references directory unless force is requested."""
    target = tmp_path / "target"
    legacy = target / "references"
    legacy.mkdir(parents=True)
    (legacy / "coding-python.md").write_text("old", encoding="utf-8")
    namespace = _namespace(name=["^software-engineer$"], target=target)

    run_install_command(repo_root, namespace)
    assert legacy.is_dir()
    assert "skip  legacy references" in capsys.readouterr().out

    namespace.force = True
    namespace.dry_run = True
    run_install_command(repo_root, namespace)
    assert legacy.is_dir()
    assert "would remove legacy references" in capsys.readouterr().out

    namespace.dry_run = False
    run_install_command(repo_root, namespace)
    assert not legacy.exists()
    assert "remove legacy references" in capsys.readouterr().out


@pytest.mark.parametrize("kind", ["file", "symlink"])
def test_legacy_references_rejects_non_directory(repo_root: Path, tmp_path: Path, kind: str) -> None:
    """Refuse to remove a legacy references path that is not a real directory."""
    target = tmp_path / "target"
    target.mkdir()
    legacy = target / "references"
    if kind == "file":
        legacy.write_text("not a directory", encoding="utf-8")
    else:
        pointee = tmp_path / "elsewhere"
        pointee.mkdir()
        legacy.symlink_to(pointee, target_is_directory=True)

    with pytest.raises(SkillsetError, match="legacy references target"):
        run_install_command(
            repo_root,
            _namespace(name=["^software-engineer$"], target=target, force=True),
        )
    assert legacy.exists()
    assert not (target / "skills").exists()


def test_dry_run_creates_no_target(repo_root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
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
        f"Skill set: {load_lock(repo_root / 'skillset.lock').skillset_version}",
        f"Target:    {target}",
        "Mode:      dry-run",
        f"would install software-engineer -> {target / 'skills/software-engineer'}",
    ]


def test_install_skips_existing_skill(repo_root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Preserve existing skill directories unless force is requested."""
    target = tmp_path / "target"
    namespace = _namespace(name=["^software-engineer$"], target=target)
    run_install_command(repo_root, namespace)

    run_install_command(repo_root, namespace)

    assert "skip  software-engineer" in capsys.readouterr().out


def test_install_rejects_symlinked_skill_destination(repo_root: Path, tmp_path: Path) -> None:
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
