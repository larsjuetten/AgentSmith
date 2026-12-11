"""Tests for rendering domain Agent Plugins packages."""

import dataclasses
import json
from pathlib import Path

import pytest
from skillset_support.catalog import ALLOWED_DOMAINS
from skillset_support.cli import run
from skillset_support.errors import SkillsetError
from skillset_support.frontmatter import parse_frontmatter
from skillset_support.lockfile import load_lock
from skillset_support.plugins import (
    PLUGIN_SCHEMA,
    RENDER_MARKER,
    broken_package_links,
    group_by_domain,
    unlink_foreign_skills,
)

PORTABLE_KEYS = {"name", "description", "license", "compatibility", "allowed-tools"}


def _render(root: Path, output: Path, *arguments: str) -> int:
    return run(["render", "plugins", "--output", str(output), *arguments], repo_root=root)


def _tree(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


def test_render_defaults_to_repository_skills_directory(source_repo: Path) -> None:
    """Render packages under skills/ when no output path is supplied."""
    assert run(["render", "plugins"], repo_root=source_repo) == 0

    assert (source_repo / "skills/engineering/plugin.json").is_file()
    assert (source_repo / "skills/engineering/skills/software-engineer/SKILL.md").is_file()
    assert not (source_repo / "dist").exists()


def test_renders_one_package_per_domain_with_every_skill(repo_root: Path, tmp_path: Path) -> None:
    """Package each skill exactly once, with a valid manifest per domain."""
    lock = load_lock(repo_root / "skillset.lock")
    output = tmp_path / "plugins"

    assert _render(repo_root, output) == 0

    assert sorted(path.name for path in output.iterdir() if path.is_dir()) == sorted(ALLOWED_DOMAINS)
    rendered_names = [path.name for path in output.glob("*/skills/*") if path.is_dir()]
    assert len(rendered_names) == len(set(rendered_names)) == len(lock.skills)
    for domain in ALLOWED_DOMAINS:
        manifest = json.loads((output / domain / "plugin.json").read_text(encoding="utf-8"))
        assert manifest["$schema"] == PLUGIN_SCHEMA
        assert manifest["name"] == domain
        assert manifest["version"] == lock.skillset_version
        rendered = sorted(path.name for path in (output / domain / "skills").iterdir())
        assert rendered == sorted(skill.name for skill in lock.skills if domain in skill.domains)
    for skill in lock.skills:
        for file in (*skill.files, *skill.references):
            for domain in skill.domains:
                assert (output / domain / "skills" / skill.name / file.target).is_file()


def test_rendered_frontmatter_is_portable(repo_root: Path, tmp_path: Path) -> None:
    """Keep only Agent Skills top-level keys and string-valued metadata."""
    output = tmp_path / "plugins"
    _render(repo_root, output, "--domain", "^documentation$")

    rendered = parse_frontmatter(output / "documentation/skills/terse-communication/SKILL.md")

    assert rendered.keys() <= PORTABLE_KEYS
    assert rendered.metadata_lists == {}
    assert rendered.scalar("domain", metadata=True) == "documentation"
    assert rendered.scalar("argument-hint", metadata=True).startswith("Optional level")
    source_body = (repo_root / "skills-src/terse-communication/SKILL.md").read_text(encoding="utf-8").split("---\n", 2)
    rendered_body = (output / "documentation/skills/terse-communication/SKILL.md").read_text(encoding="utf-8")
    assert rendered_body.endswith(source_body[2])


def test_render_copies_shared_gitlab_scripts_across_domains(repo_root: Path, tmp_path: Path) -> None:
    """Bundle byte-identical shared scripts and guidance in every selected package."""
    output = tmp_path / "plugins"
    assert _render(repo_root, output) == 0
    destinations = (
        output / "workflow/skills/create-gitlab-merge-request-discussion",
        output / "workflow/skills/resolve-gitlab-merge-request-discussion",
        output / "product-management/skills/manage-jira-stories",
    )
    for destination in destinations:
        for source in (repo_root / "scripts-src/gitlab-cli").iterdir():
            assert (destination / "scripts" / source.name).read_bytes() == source.read_bytes()
        assert (destination / "references/gitlab-cli.md").is_file()
        assert parse_frontmatter(destination / "SKILL.md").scalar("script-categories", metadata=True) == "gitlab-cli"


def test_workflow_domain_renders_github_pull_request_skill(repo_root: Path, tmp_path: Path) -> None:
    """Include the new skill and its shared reference in the workflow package."""
    output = tmp_path / "plugins"

    assert _render(repo_root, output, "--domain", "^workflow$") == 0

    package = output / "workflow"
    skill = package / "skills/create-github-pull-request"
    assert json.loads((package / "plugin.json").read_text(encoding="utf-8"))["name"] == "workflow"
    assert parse_frontmatter(skill / "SKILL.md").scalar("domain", metadata=True) == "workflow"
    assert (skill / "references/markdown-style-guide.md").is_file()
    assert broken_package_links(package) == ()


def test_links_to_skills_outside_a_package_become_text(repo_root: Path, tmp_path: Path) -> None:
    """Keep links to skills in the same package and unlink skills in other packages."""
    output = tmp_path / "plugins"
    _render(repo_root, output)
    in_documentation = (output / "documentation/skills/skill-enhancement-by-session-knowledge/SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "[Tech writer skill](../tech-writer/SKILL.md)" in in_documentation
    assert "](../software-engineer/SKILL.md)" not in in_documentation
    assert "- Software engineer skill for validating" in in_documentation
    assert all(broken_package_links(output / domain) == () for domain in ALLOWED_DOMAINS)


def test_unlink_ignores_fenced_code_and_same_package_links() -> None:
    """Rewrite only prose links that leave the package."""
    text = "[a](../a/SKILL.md) [b](../b/SKILL.md)\n```\n[b](../b/SKILL.md)\n```\n"

    result = unlink_foreign_skills(text, "skills/a/SKILL.md", frozenset({"a"}))

    assert result == "[a](../a/SKILL.md) b\n```\n[b](../b/SKILL.md)\n```\n"


def test_broken_package_links_reports_missing_and_escaping_targets(tmp_path: Path) -> None:
    """Reject links that are missing or resolve outside the plugin root."""
    (tmp_path / "outside.md").write_text("outside\n", encoding="utf-8")
    plugin = tmp_path / "plugin"
    skill = plugin / "skills/a"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("[x](missing.md) [y](../../../outside.md) [z](SKILL.md)\n", encoding="utf-8")

    assert broken_package_links(plugin) == (
        "skills/a/SKILL.md -> missing.md",
        "skills/a/SKILL.md -> ../../../outside.md",
    )


def test_render_is_reproducible_and_replaces_previous_output(repo_root: Path, tmp_path: Path) -> None:
    """Produce identical files on rerender and drop packages no longer selected."""
    output = tmp_path / "plugins"
    _render(repo_root, output)
    first = _tree(output)

    _render(repo_root, output)
    assert _tree(output) == first

    _render(repo_root, output, "--domain", "^architecture$")
    assert sorted(path.name for path in output.iterdir()) == [RENDER_MARKER, "architecture"]


def test_render_refuses_foreign_output_directory(repo_root: Path, tmp_path: Path) -> None:
    """Leave a non-empty directory untouched unless a previous render created it."""
    output = tmp_path / "plugins"
    output.mkdir()
    (output / "keep.txt").write_text("user data\n", encoding="utf-8")

    with pytest.raises(SkillsetError, match="not created by 'render plugins'"):
        _render(repo_root, output)

    assert _tree(output) == {"keep.txt": b"user data\n"}


def test_group_by_domain_rejects_unclassified_skills_and_empty_selection(repo_root: Path) -> None:
    """Fail instead of silently omitting skills, and report filters that match nothing."""
    lock = load_lock(repo_root / "skillset.lock")
    unclassified = dataclasses.replace(lock, skills=(dataclasses.replace(lock.skills[0], domains=()),))

    with pytest.raises(SkillsetError, match="without a domain"):
        group_by_domain(unclassified, [])
    with pytest.raises(SkillsetError, match="no domain packages"):
        group_by_domain(lock, ["^unknown$"])


def test_group_by_domain_rejects_multiple_domains_even_when_filtered(repo_root: Path) -> None:
    """Reject duplicate skill names before selecting individual packages."""
    lock = load_lock(repo_root / "skillset.lock")
    skill = dataclasses.replace(lock.skills[0], domains=("documentation", "engineering"))
    lock = dataclasses.replace(lock, skills=(skill,))

    with pytest.raises(SkillsetError, match=f"skills with multiple domains cannot be packaged: {skill.name}"):
        group_by_domain(lock, ["^documentation$"])


def test_render_fails_on_stale_source(source_repo: Path, tmp_path: Path) -> None:
    """Refuse to render sources that no longer match the lock."""
    skill = source_repo / "skills-src/tech-writer/SKILL.md"
    skill.write_text(skill.read_text(encoding="utf-8") + "\nchanged\n", encoding="utf-8")

    with pytest.raises(SkillsetError):
        _render(source_repo, tmp_path / "plugins")

    assert not (tmp_path / "plugins").exists()
