"""Tests for AGENTS.md profile selection, rendering, and installation."""

import argparse
import json
import shutil
from pathlib import Path

import pytest
from skillset_support.catalog import build_lock
from skillset_support.errors import SkillsetError, UsageError
from skillset_support.lockfile import load_lock
from skillset_support.profiles import (
    merge_profile_block,
    render_profile,
    run_profiles_install_command,
    run_profiles_overview_command,
    select_profile,
    select_profiles,
)


def _namespace(target: Path, **values: object) -> argparse.Namespace:
    defaults: dict[str, object] = {
        "name": ["^source-code$"],
        "skill": [],
        "target": target,
        "merge": False,
        "overwrite": False,
        "with_skills": False,
        "skills_target": target.parent / "skills-root",
        "dry_run": False,
    }
    defaults.update(values)
    return argparse.Namespace(**defaults)


@pytest.fixture
def target(tmp_path: Path) -> Path:
    """Return an existing, empty profile target directory."""
    path = tmp_path / "project/src"
    path.mkdir(parents=True)
    return path


def test_select_profile_requires_exactly_one_match(repo_root: Path) -> None:
    """Reject empty, ambiguous, and invalid profile selections."""
    lock = load_lock(repo_root / "skillset.lock")

    assert select_profile(lock, ["^test$"], []).name == "test"
    with pytest.raises(SkillsetError, match="no locked profiles match"):
        select_profile(lock, ["^missing$"], [])
    with pytest.raises(SkillsetError, match="matched: infrastructure, source-code"):
        select_profile(lock, ["e"], [])
    with pytest.raises(UsageError, match="invalid Python regular expression"):
        select_profile(lock, ["["], [])
    infrastructure = select_profile(lock, ["e"], ["^cloud-architect$"])
    assert infrastructure.name == "infrastructure"


def test_select_profiles_filters_by_required_skill(repo_root: Path) -> None:
    """Combine repeated skill filters with OR and name filters with AND."""
    lock = load_lock(repo_root / "skillset.lock")

    def names(name: list[str], skill: list[str]) -> list[str]:
        return [profile.name for profile in select_profiles(lock, name, skill)]

    assert names([], ["^software-engineer$"]) == ["source-code", "test"]
    assert names(["^test$"], ["^software-engineer$"]) == ["test"]
    assert names([], ["^tech-writer$", "^test-engineer$"]) == ["docs", "test"]
    with pytest.raises(SkillsetError, match="no locked profiles match"):
        select_profiles(lock, ["^docs$"], ["^test-engineer$"])
    with pytest.raises(UsageError, match="invalid Python regular expression"):
        select_profiles(lock, [], ["["])


def test_render_profile_fills_skills_and_strips_frontmatter(repo_root: Path) -> None:
    """Render locked skill descriptions into a self-contained profile block."""
    lock = load_lock(repo_root / "skillset.lock")
    profile = select_profile(lock, ["^source-code$"], [])
    descriptions = {skill.name: skill.description for skill in lock.skills}

    block = render_profile(repo_root, lock, profile)
    lines = block.splitlines()

    assert lines[0] == (
        f"<!-- BEGIN SKILLSET PROFILE source-code version={profile.version} "
        f"skillset={lock.skillset_version} -->"
    )
    assert lines[-1] == "<!-- END SKILLSET PROFILE source-code -->"
    assert "---" not in lines
    assert "name: source-code" not in block
    assert [line for line in lines if line.startswith("- `")] == [
        f"- `{name}`: {descriptions[name]}" for name in profile.skills
    ]
    assert "# Source Code Instructions" in lines


def test_render_profile_rejects_source_drift(repo_root: Path, tmp_path: Path) -> None:
    """Refuse to render a profile whose source no longer matches the lock."""
    shutil.copytree(repo_root / "profiles-src", tmp_path / "profiles-src")
    lock = load_lock(repo_root / "skillset.lock")
    profile = select_profile(lock, ["^test$"], [])
    source = tmp_path / profile.source
    source.write_text(source.read_text(encoding="utf-8") + "Drift.\n", "utf-8")

    with pytest.raises(SkillsetError, match="digest mismatch"):
        render_profile(tmp_path, lock, profile)


def test_install_creates_agents_md_and_warns_about_missing_skills(
    repo_root: Path, target: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Create AGENTS.md and report required skills that are not installed."""
    lock = load_lock(repo_root / "skillset.lock")
    expected = render_profile(
        repo_root, lock, select_profile(lock, ["^source-code$"], [])
    )

    assert run_profiles_install_command(repo_root, _namespace(target)) == 0

    assert (target / "AGENTS.md").read_text(encoding="utf-8") == f"{expected}\n"
    assert (target / "AGENTS.md").stat().st_mode & 0o777 == 0o644
    output = capsys.readouterr()
    assert "create profile source-code" in output.out
    assert "security-reviewer, software-engineer" in output.err
    assert "--with-skills" in output.err


def test_install_reports_collision_without_mode(repo_root: Path, target: Path) -> None:
    """Stop on an existing AGENTS.md and name both resolution options."""
    existing = target / "AGENTS.md"
    existing.write_text("# Project\n", encoding="utf-8")

    with pytest.raises(SkillsetError) as info:
        run_profiles_install_command(repo_root, _namespace(target))

    assert "already exists" in str(info.value)
    assert "--merge" in str(info.value)
    assert "--overwrite" in str(info.value)
    assert existing.read_text(encoding="utf-8") == "# Project\n"


def test_merge_preserves_user_content_and_updates_in_place(
    repo_root: Path, target: Path
) -> None:
    """Append once to a foreign file and replace the block on later merges."""
    existing = target / "AGENTS.md"
    existing.write_text("# Project\n\nOwn rules.\n", encoding="utf-8")
    namespace = _namespace(target, merge=True)

    assert run_profiles_install_command(repo_root, namespace) == 0
    first = existing.read_text(encoding="utf-8")
    assert run_profiles_install_command(repo_root, namespace) == 0

    assert existing.read_text(encoding="utf-8") == first
    assert first.startswith("# Project\n\nOwn rules.\n\n<!-- BEGIN SKILLSET PROFILE")
    assert first.count("<!-- END SKILLSET PROFILE source-code -->") == 1


def test_merge_replaces_only_the_named_block() -> None:
    """Keep blocks of other profiles and surrounding text unchanged."""
    existing = (
        "# Project\n\n"
        "<!-- BEGIN SKILLSET PROFILE source-code version=0.1.0 skillset=0.1.0 -->\n"
        "old\n"
        "<!-- END SKILLSET PROFILE source-code -->\n\n"
        "<!-- BEGIN SKILLSET PROFILE test version=1.0.0 skillset=0.8.0 -->\n"
        "test\n"
        "<!-- END SKILLSET PROFILE test -->\n"
    )
    block = (
        "<!-- BEGIN SKILLSET PROFILE source-code version=1.0.0 skillset=0.8.0 -->\n"
        "new\n"
        "<!-- END SKILLSET PROFILE source-code -->"
    )

    merged = merge_profile_block(existing, "source-code", block)

    assert merged == existing.replace(
        "version=0.1.0 skillset=0.1.0 -->\nold", "version=1.0.0 skillset=0.8.0 -->\nnew"
    )
    assert merge_profile_block("", "source-code", block) == f"{block}\n"


@pytest.mark.parametrize(
    "existing",
    [
        "<!-- BEGIN SKILLSET PROFILE source-code -->\n",
        "<!-- END SKILLSET PROFILE source-code -->\n",
        "<!-- END SKILLSET PROFILE source-code -->\n"
        "<!-- BEGIN SKILLSET PROFILE source-code -->\n",
        "<!-- BEGIN SKILLSET PROFILE source-code -->\n"
        "<!-- END SKILLSET PROFILE source-code -->\n"
        "<!-- BEGIN SKILLSET PROFILE source-code -->\n"
        "<!-- END SKILLSET PROFILE source-code -->\n",
    ],
)
def test_merge_rejects_malformed_or_duplicate_blocks(existing: str) -> None:
    """Refuse to guess block boundaries in a damaged AGENTS.md."""
    with pytest.raises(SkillsetError, match="malformed or duplicate"):
        merge_profile_block(existing, "source-code", "block")


def test_overwrite_replaces_existing_file(repo_root: Path, target: Path) -> None:
    """Replace the whole file and keep its permissions."""
    existing = target / "AGENTS.md"
    existing.write_text("# Project\n", encoding="utf-8")
    existing.chmod(0o600)

    namespace = _namespace(target, overwrite=True)
    assert run_profiles_install_command(repo_root, namespace) == 0

    content = existing.read_text(encoding="utf-8")
    assert content.startswith("<!-- BEGIN SKILLSET PROFILE source-code")
    assert "# Project" not in content
    assert existing.stat().st_mode & 0o777 == 0o600


def test_install_rejects_unsafe_targets(repo_root: Path, tmp_path: Path) -> None:
    """Reject missing targets and non-regular or symlinked destinations."""
    with pytest.raises(SkillsetError, match="must be an existing directory"):
        run_profiles_install_command(repo_root, _namespace(tmp_path / "missing"))

    linked_target = tmp_path / "linked"
    linked_target.symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(SkillsetError, match="must be an existing directory"):
        run_profiles_install_command(repo_root, _namespace(linked_target))

    symlink_dir = tmp_path / "symlink"
    symlink_dir.mkdir()
    (symlink_dir / "AGENTS.md").symlink_to(tmp_path / "elsewhere.md")
    with pytest.raises(SkillsetError, match="must not be a symlink"):
        run_profiles_install_command(repo_root, _namespace(symlink_dir, merge=True))
    assert not (tmp_path / "elsewhere.md").exists()

    directory_dir = tmp_path / "directory"
    (directory_dir / "AGENTS.md").mkdir(parents=True)
    with pytest.raises(SkillsetError, match="not a regular file"):
        run_profiles_install_command(
            repo_root, _namespace(directory_dir, overwrite=True)
        )


def test_dry_run_writes_nothing(
    repo_root: Path, target: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Preview profile and skill installation without touching the filesystem."""
    namespace = _namespace(target, dry_run=True, with_skills=True)

    assert run_profiles_install_command(repo_root, namespace) == 0

    assert not (target / "AGENTS.md").exists()
    assert not namespace.skills_target.exists()
    output = capsys.readouterr().out
    assert output.index("Mode:      dry-run") < output.index("would install")
    assert "would create profile source-code" in output


def test_with_skills_installs_required_skills_and_keeps_existing(
    repo_root: Path, target: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Install only the profile's skills and skip already installed ones."""
    namespace = _namespace(target, with_skills=True)
    existing = namespace.skills_target / "skills/software-engineer/SKILL.md"
    existing.parent.mkdir(parents=True)
    existing.write_text("local", encoding="utf-8")

    assert run_profiles_install_command(repo_root, namespace) == 0

    installed = sorted(path.name for path in existing.parent.parent.iterdir())
    assert installed == ["devops-engineer", "security-reviewer", "software-engineer"]
    assert existing.read_text(encoding="utf-8") == "local"
    output = capsys.readouterr()
    assert "skip  software-engineer" in output.out
    assert "warning" not in output.err


def test_overview_emits_json_and_human_output(
    repo_root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Show filtered profiles with their required skills."""
    namespace = argparse.Namespace(name=["^test$"], skill=[], json=True)
    assert run_profiles_overview_command(repo_root, namespace) == 0
    value = json.loads(capsys.readouterr().out)
    assert value["status"] == "current"
    assert value["profiles"] == [
        {
            "name": "test",
            "version": "1.0.0",
            "description": value["profiles"][0]["description"],
            "skills": ["software-engineer", "test-engineer"],
        }
    ]

    namespace = argparse.Namespace(name=[], skill=[], json=False)
    assert run_profiles_overview_command(repo_root, namespace) == 0
    output = capsys.readouterr().out
    for name in ("docs", "infrastructure", "source-code", "test"):
        assert f"  {name} 1.0.0" in output


def _copy_sources(repo_root: Path, destination: Path) -> Path:
    for name in ("skills-src", "references-src", "profiles-src"):
        shutil.copytree(repo_root / name, destination / name)
    return destination / "profiles-src/test/PROFILE.md"


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("name: test", "name: tests", "does not match directory"),
        ("name: test", "name: Test", "invalid profile name"),
        ('version: "1.0.0"', 'version: "latest"', "invalid semantic version"),
        ("description: Agent", "summary: Agent", "missing description"),
        (
            "    - software-engineer\n    - test-engineer\n",
            "",
            "non-empty list",
        ),
        ("    - test-engineer\n", "    - zz-unknown\n", "unsupported value"),
        (
            "    - test-engineer\n",
            "    - test-engineer\n    - software-engineer\n",
            "no duplicates",
        ),
        ("<!-- END MANAGED SKILL REFERENCES -->\n", "", "managed skill references"),
    ],
)
def test_profile_validation_rejects_invalid_metadata(
    repo_root: Path, tmp_path: Path, old: str, new: str, message: str
) -> None:
    """Reject profiles with invalid names, versions, skills, or sections."""
    path = _copy_sources(repo_root, tmp_path)
    content = path.read_text(encoding="utf-8")
    path.write_text(content.replace(old, new, 1), encoding="utf-8")

    with pytest.raises(SkillsetError, match=message):
        build_lock(tmp_path, "1.0.0")


def test_profile_validation_rejects_malformed_entries(
    repo_root: Path, tmp_path: Path
) -> None:
    """Reject stray files, extra profile files, and reversed skill markers."""
    path = _copy_sources(repo_root, tmp_path)
    extra = path.parent / "AGENTS.md"
    extra.write_text("extra", encoding="utf-8")
    with pytest.raises(SkillsetError, match="invalid profile entry"):
        build_lock(tmp_path, "1.0.0")
    extra.unlink()

    stray = tmp_path / "profiles-src/README.md"
    stray.write_text("stray", encoding="utf-8")
    with pytest.raises(SkillsetError, match="invalid profile entry"):
        build_lock(tmp_path, "1.0.0")
    stray.unlink()

    content = path.read_text(encoding="utf-8")
    start = "<!-- BEGIN MANAGED SKILL REFERENCES -->"
    end = "<!-- END MANAGED SKILL REFERENCES -->"
    swapped = content.replace(start, "@@").replace(end, start).replace("@@", end)
    path.write_text(swapped, encoding="utf-8")
    with pytest.raises(SkillsetError, match="malformed managed skill references"):
        build_lock(tmp_path, "1.0.0")


def test_missing_profiles_directory_yields_no_profiles(
    repo_root: Path, tmp_path: Path
) -> None:
    """Treat a repository without profiles-src as having no profiles."""
    for name in ("skills-src", "references-src"):
        shutil.copytree(repo_root / name, tmp_path / name)

    assert build_lock(tmp_path, "1.0.0").profiles == ()
