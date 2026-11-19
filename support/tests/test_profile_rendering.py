"""Behavior tests for template contracts, heading promotion, and locked assets."""

import json
from collections.abc import Callable
from dataclasses import replace
from importlib.resources import files
from pathlib import Path

import pytest
from markdown_it import MarkdownIt
from skillset_support.catalog import DEFAULT_PROFILE_TEMPLATE, PROFILE_TEMPLATE_FILE, build_lock, digest
from skillset_support.cli import run
from skillset_support.errors import SkillsetError
from skillset_support.frontmatter import Frontmatter
from skillset_support.lockfile import load_lock, validate_lock, write_lock
from skillset_support.markdown_headings import promote_profile
from skillset_support.profile_rendering import render_profiles
from skillset_support.profiles import select_profiles


def _override(root: Path, name: str, text: str) -> Path:
    path = root / "profiles-src" / name / PROFILE_TEMPLATE_FILE
    path.write_text(text, encoding="utf-8")
    return path


def _default(root: Path) -> str:
    return (root / DEFAULT_PROFILE_TEMPLATE).read_text(encoding="utf-8")


def _render(root: Path, *, parallel: bool = False) -> str:
    lock = build_lock(root, "1.0.0")
    return render_profiles(
        root, lock, select_profiles(lock, ["^(source-code|test)$"], []), parallel_skills=parallel
    ).content


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("# Title\n\n## Sub *heading* ##\n", "## Title\n\n### Sub *heading* ##"),
        ("Title\n=====\n\nSub heading\n-----------\n", "## Title\n\n### Sub heading"),
        ("Multi-line\nTitle\n=====\n", "## Multi-line Title"),
        ("# Title\n\n> ## Quote\n\n- ### List\n", "## Title\n\n> ### Quote\n\n- #### List"),
        ("# Title\n\n> Quote\n> -----\n", "## Title\n\n> ### Quote"),
        ("# Title\n\n- List title\n  ----------\n", "## Title\n\n- ### List title"),
        (
            "# Title\n\n```markdown\n# Code\n###### Code\n```\n\n~~~\n## Code\n~~~\n\n    # Indented code",
            "## Title\n\n```markdown\n# Code\n###### Code\n```\n\n~~~\n## Code\n~~~\n\n    # Indented code",
        ),
        ("# Title\n\nNot a # heading.\n\n##### Deep\n", "## Title\n\nNot a # heading.\n\n###### Deep"),
    ],
)
def test_promotes_markdown_headings_only(body: str, expected: str) -> None:
    """Keep code, prose, inline formatting, and quote/list containers intact."""
    _, actual = promote_profile(f"---\nname: example\n---\n\n{body}", Path("PROFILE.md"))
    assert actual == expected


@pytest.mark.parametrize("body", ["## Missing H1", "# First\n\n# Second", "> # Nested", "Intro\n\n# Title", ""])
def test_requires_a_single_leading_h1(body: str) -> None:
    """Reject bodies that cannot be nested under one document heading."""
    with pytest.raises(SkillsetError, match="exactly one top-level H1"):
        promote_profile(f"---\nname: example\n---\n{body}", Path("PROFILE.md"))


def test_h6_overflow_reports_original_source_line() -> None:
    """Reject H7 rather than silently flattening or losing the heading."""
    with pytest.raises(SkillsetError, match="PROFILE.md:7: cannot promote H6 to H7"):
        promote_profile("---\nname: test\n---\n\n# Title\n\n###### Too deep\n", Path("PROFILE.md"))
    with pytest.raises(SkillsetError, match="frontmatter boundary"):
        promote_profile("# Title", Path("PROFILE.md"))


def test_combination_is_order_independent_and_complete(
    repo_root: Path, profile_sources: dict[str, Frontmatter], skill_union: Callable[[list[str]], list[str]]
) -> None:
    """Combine all selected bodies and include every required skill just once."""
    lock = load_lock(repo_root / "skillset.lock")
    selected = select_profiles(lock, ["^test$", "^source-code$", "^test$"], [])
    document = render_profiles(repo_root, lock, selected)
    assert render_profiles(repo_root, lock, tuple(reversed(selected))).content == document.content
    tokens = MarkdownIt("commonmark").parse(document.content)
    assert sum(token.type == "heading_open" and token.tag == "h1" for token in tokens) == 1
    names = [skill.name for skill in document.skills]
    assert names == skill_union(["test", "source-code"])
    sections = [
        tokens[index + 1].content
        for index, token in enumerate(tokens)
        if token.type == "heading_open" and token.tag == "h2"
    ]
    assert [section for section in sections if section in names] == names
    for profile in selected:
        original = (repo_root / profile.source).read_text(encoding="utf-8")
        assert original.split("## Working Rules\n", 1)[1].strip() in document.content
    shared = set(profile_sources["source-code"].items("skills", metadata=True)) & set(
        profile_sources["test"].items("skills", metadata=True)
    )
    assert shared
    assert document.content.count("Applicable profiles: source-code, test.") == len(shared)
    assert "## Skill Collaboration" not in document.content
    assert document.content.endswith("\n") and not document.content.endswith("\n\n")


def test_collaboration_contract_is_explicit(repo_root: Path) -> None:
    """Check generated policy text, not the behavior of an external runtime."""
    content = _render(repo_root, parallel=True)
    for phrase in (
        "one subagent per relevant skill",
        "load its assigned skill",
        "acceptance criteria",
        "avoid conflicting edits",
        "Do not recursively delegate",
        "share evidence",
        "direct messaging",
        "parent agent must relay",
        "reconcile conflicting recommendations jointly",
        "Report unresolved disagreements",
        "only one skill is relevant",
        "subagents are unavailable",
        "explicitly disclose",
        "sequentially",
    ):
        assert phrase in content


@pytest.mark.parametrize("override_profiles", [("test",), ("test", "source-code")])
def test_one_or_identical_overrides_are_used(source_repo: Path, override_profiles: tuple[str, ...]) -> None:
    """An override applies to the whole combined document, not just its owner."""
    custom = _default(source_repo).replace("{{ document_title }}", "Custom instructions")
    for name in override_profiles:
        _override(source_repo, name, custom)
    content = _render(source_repo)
    assert content.startswith("# Custom instructions\n")
    assert "## Source Code Instructions" in content
    assert "## Test Instructions" in content


def test_conflicting_overrides_fail_before_any_install(source_repo: Path, tmp_path: Path) -> None:
    """Never choose a conflicting override by incidental selection order."""
    _override(source_repo, "source-code", _default(source_repo))
    _override(source_repo, "test", _default(source_repo) + "\nDifferent instructions.\n")
    write_lock(source_repo / "skillset.lock", build_lock(source_repo, "1.0.0"))
    project = tmp_path / "project"
    project.mkdir()
    skills = tmp_path / "skills-target"
    with pytest.raises(SkillsetError, match="conflicting profile templates"):
        run(
            [
                "install",
                "profiles",
                "--name",
                "^(test|source-code)$",
                "--target",
                str(project),
                "--with-skills",
                "--skills-target",
                str(skills),
            ],
            source_repo,
        )
    assert list(project.iterdir()) == []
    assert not skills.exists()


@pytest.mark.parametrize(
    ("template", "message"),
    [
        ("{% if %}", "cannot render"),
        ("{{ unknown_field }}", "unknown_field"),
        ('{% include "other.j2" %}', "not supported"),
        ("{{ profiles[0].__class__ }}", "unsafe"),
        ("# Incomplete\n", "include profile body"),
    ],
)
def test_template_errors_are_explicit(source_repo: Path, template: str, message: str) -> None:
    """Reject invalid syntax, context, unsafe access, or missing source bodies."""
    _override(source_repo, "test", template)
    with pytest.raises(SkillsetError, match=message):
        _render(source_repo)


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("# {{ document_title }}", "", "exactly one H1"),
        ("# {{ document_title }}", "# First\n\n# Second", "exactly one H1"),
        ("# {{ document_title }}", "> # Nested", "exactly one H1"),
        ("{{ profile.body }}", "{{ profile.body }}\n\n{{ profile.body }}", "exactly once"),
        ("## {{ skill.name }}", "### {{ skill.name }}", "required H2"),
        ("## {{ skill.name }}", "## {{ skill.name }}\n\n## {{ skill.name }}", "required H2"),
        ("{{ profile.body }}", "```\n{{ profile.body }}\n```", "required H2"),
        ("{{ skill.description }}", "", "usage description"),
        ("## Skill Collaboration", "## Coordination", "Skill Collaboration"),
    ],
)
def test_override_must_preserve_document_contract(source_repo: Path, old: str, new: str, message: str) -> None:
    """Do not accept success-shaped output missing required document structure."""
    _override(source_repo, "test", _default(source_repo).replace(old, new))
    with pytest.raises(SkillsetError, match=message):
        _render(source_repo, parallel=True)


@pytest.mark.parametrize("which", ["default", "override"])
@pytest.mark.parametrize("change", ["edit", "remove", "symlink", "directory"])
def test_templates_are_verified(source_repo: Path, which: str, change: str) -> None:
    """Detect missing, drifted, symlinked, and non-file templates."""
    override = _override(source_repo, "test", _default(source_repo))
    lock = build_lock(source_repo, "1.0.0")
    path = source_repo / DEFAULT_PROFILE_TEMPLATE if which == "default" else override
    if change == "edit":
        path.write_text("changed", encoding="utf-8")
        message = "digest mismatch"
    else:
        path.unlink()
        message = "locked source is missing"
        if change == "symlink":
            path.symlink_to(source_repo / "profiles-src/test/PROFILE.md")
            message = "must not be a symlink"
        elif change == "directory":
            path.mkdir()
    with pytest.raises(SkillsetError, match=message):
        render_profiles(source_repo, lock, select_profiles(lock, ["^test$"], []))


@pytest.mark.parametrize("change", ["default", "add", "edit", "remove"])
def test_template_changes_stale_the_lock(source_repo: Path, change: str) -> None:
    """All template assets, including override presence, affect lock freshness."""
    path = _override(source_repo, "test", _default(source_repo))
    if change == "add":
        path.unlink()
    write_lock(source_repo / "skillset.lock", build_lock(source_repo, "1.0.0"))
    if change == "remove":
        path.unlink()
    elif change == "default":
        (source_repo / DEFAULT_PROFILE_TEMPLATE).write_text("# Changed", encoding="utf-8")
    else:
        path.write_text("# Changed", encoding="utf-8")
    with pytest.raises(SkillsetError, match="out of date"):
        validate_lock(source_repo, source_repo / "skillset.lock")


def test_old_lock_regeneration_keeps_version(source_repo: Path) -> None:
    """Migrate the schema without accidentally resetting the release version."""
    path = source_repo / "skillset.lock"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["lockVersion"] = 2
    data["skillsetVersion"] = "4.5.6"
    del data["profileTemplate"]
    for profile in data["profiles"]:
        del profile["template"]
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SkillsetError, match="regenerate with"):
        load_lock(path)
    assert run(["lock", "--bump", "major"], source_repo) == 0
    lock = load_lock(path)
    assert lock.skillset_version == "5.0.0"
    assert lock.lock_version == 3


@pytest.mark.parametrize("value", ["not-json", "[]", '{"skillsetVersion": "latest"}'])
def test_regeneration_does_not_hide_invalid_previous_version(source_repo: Path, value: str) -> None:
    """An unreadable release version requires repair rather than a silent reset."""
    path = source_repo / "skillset.lock"
    path.write_text(value, encoding="utf-8")
    with pytest.raises(SkillsetError, match="release version|skillsetVersion"):
        run(["lock"], source_repo)
    assert path.read_text(encoding="utf-8") == value


@pytest.mark.parametrize(
    "template", [None, {}, {"source": "../escape", "digest": "a" * 64}, {"source": "x", "digest": "bad"}]
)
def test_invalid_locked_template_schema(source_repo: Path, template: object) -> None:
    """Reject missing template metadata, unsafe paths, and invalid digests."""
    path = source_repo / "skillset.lock"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["profileTemplate"] = template
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SkillsetError, match="profileTemplate"):
        load_lock(path)


def test_renderer_rejects_invalid_selections(repo_root: Path) -> None:
    """Reject empty selections and unknown required skills explicitly."""
    lock = load_lock(repo_root / "skillset.lock")
    with pytest.raises(SkillsetError, match="at least one profile"):
        render_profiles(repo_root, lock, ())
    profile = replace(lock.profiles[0], skills=("missing",))
    with pytest.raises(SkillsetError, match="unknown locked skill"):
        render_profiles(repo_root, lock, (profile,))


def test_default_template_is_a_package_resource(repo_root: Path) -> None:
    """Package consumers can access the same template that the catalog locks."""
    template = files("skillset_support").joinpath("templates", PROFILE_TEMPLATE_FILE)
    assert template.read_text(encoding="utf-8") == _default(repo_root)


@pytest.mark.parametrize("kind", ["symlink", "directory"])
def test_catalog_rejects_invalid_template_assets(source_repo: Path, kind: str) -> None:
    """Template overrides must be regular files just like profile sources."""
    path = source_repo / "profiles-src/test" / PROFILE_TEMPLATE_FILE
    if kind == "symlink":
        path.symlink_to(source_repo / DEFAULT_PROFILE_TEMPLATE)
    else:
        path.mkdir()
    with pytest.raises(SkillsetError, match="template must be a regular file"):
        build_lock(source_repo, "1.0.0")


def test_template_error_preserves_existing_destination(source_repo: Path, tmp_path: Path) -> None:
    """Preflight errors must not truncate an existing AGENTS.md or install skills."""
    _override(source_repo, "test", "{{ undefined_field }}")
    write_lock(source_repo / "skillset.lock", build_lock(source_repo, "1.0.0"))
    destination = tmp_path / "AGENTS.md"
    destination.write_text("# Keep me\n", encoding="utf-8")
    skills_target = tmp_path / "skills-target"
    with pytest.raises(SkillsetError, match="cannot render"):
        run(
            [
                "install",
                "profiles",
                "--name",
                "^test$",
                "--target",
                str(tmp_path),
                "--overwrite",
                "--with-skills",
                "--skills-target",
                str(skills_target),
            ],
            source_repo,
        )
    assert destination.read_text(encoding="utf-8") == "# Keep me\n"
    assert not skills_target.exists()


def test_invalid_template_encoding_is_reported(source_repo: Path) -> None:
    """Convert decoding failures into actionable install errors."""
    path = source_repo / DEFAULT_PROFILE_TEMPLATE
    path.write_bytes(b"\xff")
    lock = build_lock(source_repo, "1.0.0")
    with pytest.raises(SkillsetError, match="cannot read"):
        render_profiles(source_repo, lock, select_profiles(lock, ["^test$"], []))


def test_render_rejects_malformed_profile_markers(source_repo: Path) -> None:
    """Direct rendering still diagnoses a malformed managed section explicitly."""
    lock = load_lock(source_repo / "skillset.lock")
    profile = select_profiles(lock, ["^test$"], [])[0]
    path = source_repo / profile.source
    path.write_text(
        path.read_text(encoding="utf-8").replace("<!-- END MANAGED SKILL REFERENCES -->", ""), encoding="utf-8"
    )
    profile = replace(profile, digest=digest(path))
    with pytest.raises(SkillsetError, match="managed skill references"):
        render_profiles(source_repo, lock, (profile,))
