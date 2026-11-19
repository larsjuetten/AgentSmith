"""Tests for AGENTS.md profile selection, rendering, and installation."""

import argparse
import json
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
from skillset_support.catalog import DEFAULT_PROFILE_TEMPLATE, build_lock
from skillset_support.errors import SkillsetError, UsageError
from skillset_support.frontmatter import Frontmatter
from skillset_support.lockfile import load_lock, write_lock
from skillset_support.markdown_headings import headings
from skillset_support.profile_rendering import render_profiles
from skillset_support.profiles import (
    run_profiles_install_command,
    run_profiles_overview_command,
    select_profiles,
)


def _namespace(target: Path, **values: object) -> argparse.Namespace:
    defaults: dict[str, object] = {
        "name": ["^source-code$"],
        "skill": [],
        "target": target,
        "parallel_skills": False,
        "overwrite": False,
        "merge": False,
        "with_skills": False,
        "skills_target": target.parent / "skills-root",
        "dry_run": False,
        "content": False,
        "diff": False,
    }
    defaults.update(values)
    return argparse.Namespace(**defaults)


@pytest.fixture
def target(tmp_path: Path) -> Path:
    """Return an existing, empty profile target directory."""
    path = tmp_path / "project/src"
    path.mkdir(parents=True)
    return path


def test_select_profiles_allows_multiple_matches(repo_root: Path, profile_sources: dict[str, Frontmatter]) -> None:
    """Accept multi-profile selections but reject empty or invalid filters."""
    lock = load_lock(repo_root / "skillset.lock")

    assert select_profiles(lock, ["^test$"], [])[0].name == "test"
    with pytest.raises(SkillsetError, match="no locked profiles match"):
        select_profiles(lock, ["^missing$"], [])
    assert [profile.name for profile in select_profiles(lock, ["e"], [])] == [
        name for name in sorted(profile_sources) if "e" in name
    ]
    with pytest.raises(UsageError, match="invalid Python regular expression"):
        select_profiles(lock, ["["], [])
    infrastructure = select_profiles(lock, ["e"], ["^cloud-architect$"])[0]
    assert infrastructure.name == "infrastructure"


def test_select_profiles_filters_by_required_skill(repo_root: Path, profile_sources: dict[str, Frontmatter]) -> None:
    """Combine repeated skill filters with OR and name filters with AND."""
    lock = load_lock(repo_root / "skillset.lock")

    def names(name: list[str], skill: list[str]) -> list[str]:
        return [profile.name for profile in select_profiles(lock, name, skill)]

    def requiring(*skills: str) -> list[str]:
        return [
            name
            for name, metadata in sorted(profile_sources.items())
            if set(skills) & set(metadata.items("skills", metadata=True))
        ]

    assert names([], ["^software-engineer$"]) == requiring("software-engineer")
    assert names(["^test$"], ["^software-engineer$"]) == ["test"]
    assert names([], ["^tech-writer$", "^test-engineer$"]) == requiring("tech-writer", "test-engineer")
    with pytest.raises(SkillsetError, match="no locked profiles match"):
        select_profiles(lock, ["^docs$"], ["^test-engineer$"])
    with pytest.raises(UsageError, match="invalid Python regular expression"):
        select_profiles(lock, [], ["["])


def test_render_profiles_fills_skills_and_strips_frontmatter(repo_root: Path) -> None:
    """Render skill descriptions once and promote each profile's headings."""
    lock = load_lock(repo_root / "skillset.lock")
    selected = select_profiles(lock, ["^source-code$"], [])
    profile = selected[0]
    descriptions = {skill.name: skill.description for skill in lock.skills}

    block = render_profiles(repo_root, lock, selected).content
    lines = block.splitlines()

    assert lines[0] == "# Agent Instructions"
    assert "<!-- END SKILLSET PROFILE source-code -->" in lines
    assert "---" not in lines
    assert "name: source-code" not in block
    for name in profile.skills:
        assert block.count(descriptions[name]) == 1
        assert f"## {name}" in lines
    assert "## Source Code Instructions" in lines
    assert "### Working Rules" in lines


def test_render_profile_rejects_source_drift(repo_root: Path, tmp_path: Path) -> None:
    """Refuse to render a profile whose source no longer matches the lock."""
    shutil.copytree(repo_root / "profiles-src", tmp_path / "profiles-src")
    lock = load_lock(repo_root / "skillset.lock")
    profile = select_profiles(lock, ["^test$"], [])[0]
    source = tmp_path / profile.source
    source.write_text(source.read_text(encoding="utf-8") + "Drift.\n", "utf-8")

    with pytest.raises(SkillsetError, match="digest mismatch"):
        render_profiles(tmp_path, lock, (profile,))


def test_install_creates_agents_md_and_warns_about_missing_skills(
    repo_root: Path, target: Path, capsys: pytest.CaptureFixture[str], profile_sources: dict[str, Frontmatter]
) -> None:
    """Create AGENTS.md and report required skills that are not installed."""
    lock = load_lock(repo_root / "skillset.lock")
    expected = render_profiles(repo_root, lock, select_profiles(lock, ["^source-code$"], [])).content

    assert run_profiles_install_command(repo_root, _namespace(target)) == 0

    assert (target / "AGENTS.md").read_text(encoding="utf-8") == expected
    assert (target / "AGENTS.md").stat().st_mode & 0o777 == 0o644
    output = capsys.readouterr()
    assert "create profiles source-code" in output.out
    assert ", ".join(profile_sources["source-code"].items("skills", metadata=True)) in output.err
    assert "--with-skills" in output.err


def test_product_management_installs_jira_profile_and_skill(repo_root: Path, target: Path) -> None:
    """Install Jira guidance into AGENTS.md and the required skill separately."""
    namespace = _namespace(target, name=["^product-management$"], with_skills=True)

    assert run_profiles_install_command(repo_root, namespace) == 0

    content = (target / "AGENTS.md").read_text(encoding="utf-8")
    assert "## Product Management Instructions" in content
    assert "- [manage-jira-stories](#manage-jira-stories)" in content
    assert "## manage-jira-stories" in content
    installed = namespace.skills_target / "skills/manage-jira-stories/SKILL.md"
    assert installed.read_bytes() == (repo_root / "skills-src/manage-jira-stories/SKILL.md").read_bytes()


def test_install_transparency_profile_with_unclassified_skill(repo_root: Path, target: Path) -> None:
    """Install a profile and all local skill assets without optional classifications."""
    namespace = _namespace(target, name=["^agent-transparency$"], with_skills=True)

    assert run_profiles_install_command(repo_root, namespace) == 0

    content = (target / "AGENTS.md").read_text(encoding="utf-8")
    assert "- [agent-transparency-logging](#agent-transparency-logging)" in content
    assert "## agent-transparency-logging" in content
    installed = namespace.skills_target / "skills/agent-transparency-logging"
    for relative in (
        "SKILL.md",
        "contract/transparency-contract.md",
        "examples/session-events.jsonl",
        "schema/session-event.schema.json",
    ):
        source = repo_root / "skills-src/agent-transparency-logging" / relative
        assert (installed / relative).read_bytes() == source.read_bytes()
    assert not (installed / "references").exists()


def test_install_reports_collision_without_mode(repo_root: Path, target: Path) -> None:
    """Stop on an existing AGENTS.md and require an explicit collision mode."""
    existing = target / "AGENTS.md"
    existing.write_text("# Project\n", encoding="utf-8")

    with pytest.raises(SkillsetError) as info:
        run_profiles_install_command(repo_root, _namespace(target))

    assert "already exists" in str(info.value)
    assert "--merge" in str(info.value)
    assert "--overwrite" in str(info.value)
    assert existing.read_text(encoding="utf-8") == "# Project\n"


def test_overwrite_replaces_existing_file(repo_root: Path, target: Path) -> None:
    """Replace the whole file and keep its permissions."""
    existing = target / "AGENTS.md"
    existing.write_text("# Project\n", encoding="utf-8")
    existing.chmod(0o600)

    namespace = _namespace(target, overwrite=True)
    assert run_profiles_install_command(repo_root, namespace) == 0

    content = existing.read_text(encoding="utf-8")
    assert content.startswith("# Agent Instructions")
    assert "# Project" not in content
    assert existing.stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("original", ["", "# Project", "# Project\n", "# Project\n\n", "# Projekt: café\r\n"])
def test_merge_preserves_existing_bytes_and_permissions(repo_root: Path, target: Path, original: str) -> None:
    """Append a managed document without altering any original bytes."""
    destination = target / "AGENTS.md"
    destination.write_bytes(original.encode("utf-8"))
    destination.chmod(0o600)
    lock = load_lock(repo_root / "skillset.lock")
    rendered = render_profiles(repo_root, lock, select_profiles(lock, ["^source-code$"], [])).content

    assert run_profiles_install_command(repo_root, _namespace(target, merge=True)) == 0

    merged = destination.read_bytes()
    assert merged.startswith(original.encode("utf-8"))
    assert f"<!-- BEGIN SKILLSET PROFILES -->\n{rendered}<!-- END SKILLSET PROFILES -->\n".encode() in merged
    assert destination.stat().st_mode & 0o777 == 0o600
    assert run_profiles_install_command(repo_root, _namespace(target, merge=True)) == 0
    assert destination.read_bytes() == merged


def test_merge_creates_managed_file(repo_root: Path, target: Path) -> None:
    """Use the same managed format when no destination exists."""
    assert run_profiles_install_command(repo_root, _namespace(target, merge=True)) == 0
    content = (target / "AGENTS.md").read_text(encoding="utf-8")
    assert content.startswith("<!-- BEGIN SKILLSET PROFILES -->\n# Agent Instructions\n")
    assert content.endswith("<!-- END SKILLSET PROFILES -->\n")


def test_merge_updates_crlf_block_without_touching_surrounding_bytes(repo_root: Path, target: Path) -> None:
    """Locate CRLF markers and preserve the prefix and suffix, even without a final newline."""
    destination = target / "AGENTS.md"
    prefix = b"# Local\r\n\r\n"
    suffix = b"\r\n\r\n# Footer\r\nKeep"
    destination.write_bytes(
        prefix + b"<!-- BEGIN SKILLSET PROFILES -->\r\nold\r\n<!-- END SKILLSET PROFILES -->" + suffix
    )
    assert run_profiles_install_command(repo_root, _namespace(target, merge=True)) == 0
    merged = destination.read_bytes()
    assert merged.startswith(prefix + b"<!-- BEGIN SKILLSET PROFILES -->\n# Agent Instructions")
    assert merged.endswith(b"<!-- END SKILLSET PROFILES -->" + suffix)
    assert b"\nold" not in merged


def test_merge_rejects_reserved_markers_in_template(source_repo: Path, target: Path) -> None:
    """Reject nested managed blocks from a valid locked template before writing."""
    template = source_repo / DEFAULT_PROFILE_TEMPLATE
    template.write_text(template.read_text(encoding="utf-8") + "\n<!-- BEGIN SKILLSET PROFILES -->\n", encoding="utf-8")
    write_lock(source_repo / "skillset.lock", build_lock(source_repo, "1.0.0"))
    with pytest.raises(SkillsetError, match="reserved merge markers"):
        run_profiles_install_command(source_repo, _namespace(target, merge=True, with_skills=True))
    assert not (target / "AGENTS.md").exists()
    assert not _namespace(target).skills_target.exists()


@pytest.mark.parametrize("wrapper", ["```\n{}\n```\n", "<!-- example\n{}\n-->\n"])
def test_merge_rejects_marker_examples(repo_root: Path, target: Path, wrapper: str) -> None:
    """Never replace user code examples or markers nested in other comments."""
    original = wrapper.format("<!-- BEGIN SKILLSET PROFILES -->\nexample\n<!-- END SKILLSET PROFILES -->")
    destination = target / "AGENTS.md"
    destination.write_text(original, encoding="utf-8")
    with pytest.raises(SkillsetError, match="must be top-level HTML comments"):
        run_profiles_install_command(repo_root, _namespace(target, merge=True))
    assert destination.read_text(encoding="utf-8") == original


def test_merge_replaces_only_managed_block(repo_root: Path, target: Path) -> None:
    """Keep legacy content and a trailing section while replacing selection and settings."""
    destination = target / "AGENTS.md"
    prefix = b"# Local\r\n\r\n<!-- BEGIN SKILLSET PROFILE obsolete -->\r\nlegacy\r\n"
    destination.write_bytes(prefix)
    assert (
        run_profiles_install_command(
            repo_root, _namespace(target, merge=True, name=["^(source-code|test)$"], parallel_skills=True)
        )
        == 0
    )
    suffix = b"\r\n# More local instructions\r\nKeep these.\r\n"
    destination.write_bytes(destination.read_bytes() + suffix)

    assert run_profiles_install_command(repo_root, _namespace(target, merge=True, name=["^test$"])) == 0

    merged = destination.read_bytes()
    assert merged.startswith(prefix)
    assert merged.endswith(suffix)
    assert b"Source Code Instructions" not in merged
    assert b"Skill Collaboration" not in merged
    assert merged.count(b"<!-- BEGIN SKILLSET PROFILES -->") == 1
    assert merged.count(b"## Test Instructions") == 1
    assert run_profiles_install_command(repo_root, _namespace(target, merge=True, name=["^test$"])) == 0
    assert destination.read_bytes() == merged


@pytest.mark.parametrize(
    "original",
    [
        "<!-- BEGIN SKILLSET PROFILES -->\n",
        "<!-- END SKILLSET PROFILES -->\n",
        "<!-- END SKILLSET PROFILES -->\n<!-- BEGIN SKILLSET PROFILES -->\n",
        "<!-- BEGIN SKILLSET PROFILES -->\n<!-- BEGIN SKILLSET PROFILES -->\n<!-- END SKILLSET PROFILES -->\n",
        "<!-- BEGIN SKILLSET PROFILES -->\n<!-- END SKILLSET PROFILES -->\n<!-- END SKILLSET PROFILES -->\n",
        "prefix <!-- BEGIN SKILLSET PROFILES -->\n<!-- END SKILLSET PROFILES -->\n",
        "<!-- BEGIN SKILLSET PROFILES -->\n<!-- END SKILLSET PROFILES --> suffix\n",
    ],
)
@pytest.mark.parametrize("dry_run", [False, True])
def test_merge_rejects_malformed_markers_before_installing_skills(
    repo_root: Path, target: Path, original: str, dry_run: bool
) -> None:
    """Refuse ambiguous boundaries before any profile or skill writes."""
    destination = target / "AGENTS.md"
    destination.write_text(original, encoding="utf-8")
    namespace = _namespace(target, merge=True, with_skills=True, dry_run=dry_run)
    with pytest.raises(SkillsetError, match="malformed merge markers"):
        run_profiles_install_command(repo_root, namespace)
    assert destination.read_text(encoding="utf-8") == original
    assert not namespace.skills_target.exists()


def test_merge_reports_read_errors(repo_root: Path, target: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Report invalid UTF-8 and filesystem failures without changing the destination."""
    destination = target / "AGENTS.md"
    original = b"\xff"
    destination.write_bytes(original)
    with pytest.raises(SkillsetError, match="cannot read .* for merge"):
        run_profiles_install_command(repo_root, _namespace(target, merge=True))
    assert destination.read_bytes() == original

    read_bytes = Path.read_bytes

    def fail_read(path: Path) -> bytes:
        if path == destination:
            raise PermissionError("read denied")
        return read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", fail_read)
    with pytest.raises(SkillsetError, match="cannot read .* for merge: read denied"):
        run_profiles_install_command(repo_root, _namespace(target, merge=True))


def test_merge_dry_run_previews_exact_result(repo_root: Path, target: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Preview the full merge and diff without modifying either install target."""
    destination = target / "AGENTS.md"
    original = b"# Project\n\nKeep this.\n"
    destination.write_bytes(original)
    namespace = _namespace(target, merge=True, with_skills=True, dry_run=True, content=True, diff=True)
    assert run_profiles_install_command(repo_root, namespace) == 0
    preview = capsys.readouterr().out
    assert destination.read_bytes() == original
    assert not namespace.skills_target.exists()
    assert "would merge profiles source-code" in preview
    assert "# Project\n\nKeep this.\n" in preview
    assert "+<!-- BEGIN SKILLSET PROFILES -->" in preview
    assert "-Keep this." not in preview

    namespace.dry_run = namespace.content = namespace.diff = False
    assert run_profiles_install_command(repo_root, namespace) == 0
    assert destination.read_text(encoding="utf-8") in preview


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
        run_profiles_install_command(repo_root, _namespace(symlink_dir, overwrite=True))
    assert not (tmp_path / "elsewhere.md").exists()

    directory_dir = tmp_path / "directory"
    (directory_dir / "AGENTS.md").mkdir(parents=True)
    with pytest.raises(SkillsetError, match="not a regular file"):
        run_profiles_install_command(repo_root, _namespace(directory_dir, overwrite=True))


def test_dry_run_writes_nothing(repo_root: Path, target: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Preview profile and skill installation without touching the filesystem."""
    namespace = _namespace(target, dry_run=True, with_skills=True)

    assert run_profiles_install_command(repo_root, namespace) == 0

    assert not (target / "AGENTS.md").exists()
    assert not namespace.skills_target.exists()
    output = capsys.readouterr().out
    assert output.index("Mode:      dry-run") < output.index("would install")
    assert "would create profiles source-code" in output


def test_with_skills_installs_required_skills_and_keeps_existing(
    repo_root: Path, target: Path, capsys: pytest.CaptureFixture[str], profile_sources: dict[str, Frontmatter]
) -> None:
    """Install only the profile's skills and skip already installed ones."""
    namespace = _namespace(target, with_skills=True)
    existing = namespace.skills_target / "skills/software-engineer/SKILL.md"
    existing.parent.mkdir(parents=True)
    existing.write_text("local", encoding="utf-8")

    assert run_profiles_install_command(repo_root, namespace) == 0

    installed = sorted(path.name for path in existing.parent.parent.iterdir())
    assert installed == sorted(profile_sources["source-code"].items("skills", metadata=True))
    assert existing.read_text(encoding="utf-8") == "local"
    output = capsys.readouterr()
    assert "skip  software-engineer" in output.out
    assert "warning" not in output.err


def test_overview_emits_json_and_human_output(
    repo_root: Path, capsys: pytest.CaptureFixture[str], profile_sources: dict[str, Frontmatter]
) -> None:
    """Show filtered profiles with their required skills."""
    namespace = argparse.Namespace(name=["^test$"], skill=[], json=True)
    assert run_profiles_overview_command(repo_root, namespace) == 0
    value = json.loads(capsys.readouterr().out)
    assert value["status"] == "current"
    assert value["profiles"] == [
        {
            "name": "test",
            "version": profile_sources["test"].scalar("version", metadata=True),
            "description": value["profiles"][0]["description"],
            "skills": list(profile_sources["test"].items("skills", metadata=True)),
        }
    ]

    namespace = argparse.Namespace(name=[], skill=[], json=False)
    assert run_profiles_overview_command(repo_root, namespace) == 0
    output = capsys.readouterr().out
    for name, metadata in profile_sources.items():
        assert f"  {name} {metadata.scalar('version', metadata=True)}" in output


def _copy_sources(repo_root: Path, destination: Path) -> Path:
    for name in ("skills-src", "references-src", "profiles-src"):
        shutil.copytree(repo_root / name, destination / name)
    templates = Path(DEFAULT_PROFILE_TEMPLATE).parent
    shutil.copytree(repo_root / templates, destination / templates)
    return destination / "profiles-src/test/PROFILE.md"


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("name: test", "name: tests", "does not match directory"),
        ("name: test", "name: Test", "invalid profile name"),
        ('version: "1.0.0"', 'version: "latest"', "invalid semantic version"),
        ("description: Agent instructions for directories that contain automated tests.\n", "", "missing description"),
        ("description: Agent", "summary: Agent", "unsupported frontmatter key\\(s\\): summary"),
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


def test_profile_validation_rejects_malformed_entries(repo_root: Path, tmp_path: Path) -> None:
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


def test_missing_profiles_directory_yields_no_profiles(repo_root: Path, tmp_path: Path) -> None:
    """Treat a repository without profiles-src as having no profiles."""
    for name in ("skills-src", "references-src"):
        shutil.copytree(repo_root / name, tmp_path / name)
    templates = Path(DEFAULT_PROFILE_TEMPLATE).parent
    shutil.copytree(repo_root / templates, tmp_path / templates)

    assert build_lock(tmp_path, "1.0.0").profiles == ()


def test_multiple_profiles_install_exact_skill_union(
    repo_root: Path, target: Path, skill_union: Callable[[list[str]], list[str]]
) -> None:
    """Install every required skill once and preserve canonical ordering."""
    namespace = _namespace(target, name=["^test$", "^source-code$"], with_skills=True, parallel_skills=True)
    assert run_profiles_install_command(repo_root, namespace) == 0
    content = (target / "AGENTS.md").read_text(encoding="utf-8")
    parsed = headings(content)
    assert sum(heading.level == 1 for heading in parsed) == 1
    names = skill_union(["test", "source-code"])
    assert [heading.text for heading in parsed if heading.text in names] == names
    assert sorted(path.name for path in (namespace.skills_target / "skills").iterdir()) == sorted(names)
    assert content.index("## Source Code Instructions") < content.index("## Test Instructions")
    assert "## Skill Collaboration" in content


def test_overwrite_is_repeatable_and_inherits_nothing(repo_root: Path, target: Path) -> None:
    """Overwrite removes old profiles, parallel mode, legacy blocks, and user text."""
    destination = target / "AGENTS.md"
    destination.write_text("# Local\n\n<!-- BEGIN SKILLSET PROFILE obsolete -->\nlegacy", encoding="utf-8")
    first = _namespace(target, overwrite=True, parallel_skills=True)
    assert run_profiles_install_command(repo_root, first) == 0
    assert "Local" not in destination.read_text(encoding="utf-8")
    second = _namespace(target, name=["^test$"], overwrite=True)
    assert run_profiles_install_command(repo_root, second) == 0
    content = destination.read_text(encoding="utf-8")
    assert "Skill Collaboration" not in content
    assert "Source Code Instructions" not in content
    assert "legacy" not in content
    assert run_profiles_install_command(repo_root, second) == 0
    assert destination.read_text(encoding="utf-8") == content
