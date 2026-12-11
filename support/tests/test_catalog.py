"""Tests for source catalog and lock behavior."""

import json
import re
import shutil
from pathlib import Path

import pytest
from skillset_support.catalog import (
    DEFAULT_PROFILE_TEMPLATE,
    SEMANTIC_VERSION,
    build_lock,
    discover_skills,
    validate_sources,
)
from skillset_support.errors import SkillsetError, UsageError
from skillset_support.frontmatter import Frontmatter
from skillset_support.lockfile import (
    bump_version,
    load_lock,
    serialize_lock,
    validate_lock,
    write_lock,
)


def test_committed_lock_matches_source_catalog(
    repo_root: Path, skill_sources: dict[str, Frontmatter], profile_sources: dict[str, Frontmatter]
) -> None:
    """Require generated content to match the committed lock exactly."""
    validate_lock(repo_root, repo_root / "skillset.lock")
    lock = load_lock(repo_root / "skillset.lock")

    assert SEMANTIC_VERSION.fullmatch(lock.skillset_version)
    assert lock.lock_version == 3
    assert [skill.name for skill in lock.skills] == sorted(skill_sources)
    commit_series = next(skill for skill in lock.skills if skill.name == "commit-series")
    assert commit_series.version == skill_sources["commit-series"].scalar("version", metadata=True)
    assert commit_series.domains == ("workflow",)
    assert commit_series.categories == ("git-commits",)
    assert {reference.name for reference in commit_series.references} == {"conventional-commits.md"}
    assert [profile.name for profile in lock.profiles] == sorted(profile_sources)
    assert [skill.name for skill in lock.skills] == sorted(skill.name for skill in lock.skills)
    assert all(len(source.digest) == 64 for skill in lock.skills for source in (*skill.files, *skill.references))


def test_skill_enhancement_skill_is_packaged_outside_profiles(
    repo_root: Path, skill_sources: dict[str, Frontmatter]
) -> None:
    """Expose the maintenance skill with commit and Markdown guidance, in no profile."""
    lock = load_lock(repo_root / "skillset.lock")
    skill = next(skill for skill in lock.skills if skill.name == "skill-enhancement-by-session-knowledge")

    assert skill.version == skill_sources[skill.name].scalar("version", metadata=True)
    assert skill.domains == ("documentation",)
    assert skill.categories == ("git-commits", "write-markdown")
    assert {source.target for source in skill.files} == {"SKILL.md"}
    assert {reference.target for reference in skill.references} == {
        "references/conventional-commits.md",
        "references/markdown-style-guide.md",
    }
    assert all(skill.name not in profile.skills for profile in lock.profiles)


def test_create_gitlab_mr_discussion_skill_is_packaged_with_review_guidance(
    repo_root: Path, skill_sources: dict[str, Frontmatter]
) -> None:
    """Expose the MR review workflow with its category-provided guidance."""
    lock = load_lock(repo_root / "skillset.lock")
    skill = next(skill for skill in lock.skills if skill.name == "create-gitlab-merge-request-discussion")

    assert skill.version == skill_sources[skill.name].scalar("version", metadata=True)
    assert skill.domains == ("workflow",)
    assert skill.categories == ("code-reviews", "gitlab-cli", "review-merge-requests")
    assert {source.target for source in skill.files} == {
        "SKILL.md",
        "scripts/lookup-mr.sh",
        "scripts/lookup-discussions.sh",
        "scripts/lookup-issues.sh",
    }
    assert {reference.target for reference in skill.references} == {
        "references/clean-code.md",
        "references/code-smells.md",
        "references/gitlab-cli.md",
        "references/merge-request-guidelines.md",
    }
    source_code = next(profile for profile in lock.profiles if profile.name == "source-code")
    assert "create-gitlab-merge-request-discussion" in source_code.skills


def test_resolve_gitlab_mr_discussion_skill_is_packaged_with_review_guidance(
    repo_root: Path, skill_sources: dict[str, Frontmatter]
) -> None:
    """Expose the MR discussion workflow with its category-provided guidance."""
    lock = load_lock(repo_root / "skillset.lock")
    skill = next(skill for skill in lock.skills if skill.name == "resolve-gitlab-merge-request-discussion")

    assert skill.version == skill_sources[skill.name].scalar("version", metadata=True)
    assert skill.domains == ("workflow",)
    assert skill.categories == ("gitlab-cli", "review-merge-requests")
    assert {source.target for source in skill.files} == {
        "SKILL.md",
        "scripts/lookup-mr.sh",
        "scripts/lookup-discussions.sh",
        "scripts/lookup-issues.sh",
    }
    assert {reference.target for reference in skill.references} == {
        "references/gitlab-cli.md",
        "references/merge-request-guidelines.md",
    }


def test_jira_story_skill_is_packaged_with_markdown_guidance(
    repo_root: Path, skill_sources: dict[str, Frontmatter]
) -> None:
    """Expose the Jira workflow with its category-provided reference bundle."""
    lock = load_lock(repo_root / "skillset.lock")
    skill = next(skill for skill in lock.skills if skill.name == "manage-jira-stories")

    assert skill.version == skill_sources[skill.name].scalar("version", metadata=True)
    assert skill.domains == ("product-management",)
    assert skill.categories == ("gitlab-cli", "write-markdown")
    assert {source.target for source in skill.files} == {
        "SKILL.md",
        "scripts/lookup-mr.sh",
        "scripts/lookup-discussions.sh",
        "scripts/lookup-issues.sh",
    }
    assert {reference.target for reference in skill.references} == {
        "references/gitlab-cli.md",
        "references/markdown-style-guide.md",
    }


def test_category_intersection_resolves_references(repo_root: Path) -> None:
    """Include references sharing at least one skill category."""
    lock = build_lock(repo_root, "5.0.0")
    software_engineer = next(skill for skill in lock.skills if skill.name == "software-engineer")
    references = {reference.name for reference in software_engineer.references}

    assert software_engineer.categories == (
        "code-reviews",
        "coding-clean-code",
        "coding-golang",
        "coding-python",
        "coding-shell-scripts",
        "git-commits",
        "write-markdown",
    )
    assert software_engineer.domains == ("engineering",)
    assert "clean-code.md" in references
    assert "code-smells.md" in references
    assert "golang.md" in references
    assert "python.md" in references
    assert "shell.md" in references
    assert "markdown-style-guide.md" in references

    targets = {reference.target for reference in software_engineer.references}
    assert "references/clean-code.md" in targets
    assert "references/code-smells.md" in targets
    assert "references/golang.md" in targets
    assert "references/python.md" in targets
    assert "references/shell.md" in targets
    assert "references/markdown-style-guide.md" in targets
    assert all(reference.target == f"references/{reference.name}" for reference in software_engineer.references)


def test_shared_scripts_follow_category_and_lock_drift(source_repo: Path) -> None:
    """Share identical locked sources only with skills selecting the category."""
    lock = load_lock(source_repo / "skillset.lock")
    selected = [skill for skill in lock.skills if "gitlab-cli" in skill.script_categories]
    assert len(selected) == 3
    expected_sources = {
        f"scripts-src/gitlab-cli/{name}" for name in ("lookup-mr.sh", "lookup-discussions.sh", "lookup-issues.sh")
    }
    for skill in selected:
        assert {file.source for file in skill.files if file.target.startswith("scripts/")} == expected_sources
    assert not any(
        file.source.startswith("scripts-src/gitlab-cli/")
        for skill in lock.skills
        if "gitlab-cli" not in skill.script_categories
        for file in skill.files
    )

    script = source_repo / "scripts-src/gitlab-cli/lookup-mr.sh"
    script.write_text(script.read_text(encoding="utf-8") + "\n# drift\n", encoding="utf-8")
    with pytest.raises(SkillsetError, match="out of date"):
        validate_lock(source_repo, source_repo / "skillset.lock")


@pytest.mark.parametrize("collision", ["local-file", "local-directory", "empty-directory", "symlink", "other-category"])
def test_shared_scripts_reject_target_collisions(
    source_repo: Path, collision: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Never silently overwrite skill-local files or scripts from another category."""
    if collision == "other-category":
        monkeypatch.setattr(
            "skillset_support.catalog.ALLOWED_SCRIPT_CATEGORIES", ("gitlab-cli", "review-merge-requests")
        )
        skill = source_repo / "skills-src/create-gitlab-merge-request-discussion/SKILL.md"
        content = skill.read_text(encoding="utf-8").replace(
            "  script-categories:\n    - gitlab-cli\n",
            "  script-categories:\n    - gitlab-cli\n    - review-merge-requests\n",
        )
        skill.write_text(content, encoding="utf-8")
        path = source_repo / "scripts-src/review-merge-requests/lookup-mr.sh"
    else:
        path = source_repo / "skills-src/create-gitlab-merge-request-discussion/scripts/lookup-mr.sh"
        if collision == "local-directory":
            path = path / "nested"
    path.parent.mkdir(parents=True, exist_ok=True)
    if collision == "empty-directory":
        path.mkdir()
    elif collision == "symlink":
        path.symlink_to("missing")
    else:
        path.write_text("collision\n", encoding="utf-8")

    with pytest.raises(SkillsetError, match="shared script target collision"):
        build_lock(source_repo, "1.0.0")


@pytest.mark.parametrize("invalid", ["unknown-category", "nested-directory", "symlink"])
def test_shared_scripts_reject_invalid_entries(source_repo: Path, invalid: str) -> None:
    """Reject ambiguous categories, directories and symlinked script sources."""
    if invalid == "unknown-category":
        (source_repo / "scripts-src/unknown").mkdir()
    elif invalid == "nested-directory":
        (source_repo / "scripts-src/gitlab-cli/nested").mkdir()
    else:
        (source_repo / "scripts-src/gitlab-cli/link").symlink_to("lookup-mr.sh")

    with pytest.raises(SkillsetError, match="invalid scripts category directory|shared script must be a regular file"):
        build_lock(source_repo, "1.0.0")


def test_script_and_reference_categories_are_independent(source_repo: Path) -> None:
    """Selecting shared scripts and selecting guidance are separate decisions."""
    reference_only = source_repo / "skills-src/resolve-gitlab-merge-request-discussion/SKILL.md"
    text = reference_only.read_text(encoding="utf-8").replace("  script-categories:\n    - gitlab-cli\n", "")
    reference_only.write_text(text, encoding="utf-8")
    scripts_only = source_repo / "skills-src/manage-jira-stories/SKILL.md"
    text = scripts_only.read_text(encoding="utf-8").replace(
        "  reference-categories:\n    - gitlab-cli\n", "  reference-categories:\n"
    )
    text = text.replace("- [GitLab lookup script guidance](references/gitlab-cli.md)\n", "")
    scripts_only.write_text(text, encoding="utf-8")

    skills = {skill.name: skill for skill in build_lock(source_repo, "1.0.0").skills}
    reference_skill = skills["resolve-gitlab-merge-request-discussion"]
    script_skill = skills["manage-jira-stories"]
    assert any(reference.name == "gitlab-cli.md" for reference in reference_skill.references)
    assert not any(file.source.startswith("scripts-src/") for file in reference_skill.files)
    assert any(file.source.startswith("scripts-src/gitlab-cli/") for file in script_skill.files)
    assert not any(reference.name == "gitlab-cli.md" for reference in script_skill.references)


@pytest.mark.parametrize(
    "declaration",
    [
        "  script-categories: gitlab-cli\n",
        "  script-categories:\n    - unknown\n",
        "  script-categories:\n    - gitlab-cli\n    - gitlab-cli\n",
    ],
)
def test_script_category_metadata_is_validated(source_repo: Path, declaration: str) -> None:
    """Reject scalar, unsupported, or repeated script category declarations."""
    path = source_repo / "skills-src/manage-jira-stories/SKILL.md"
    text = path.read_text(encoding="utf-8").replace("  script-categories:\n    - gitlab-cli\n", declaration)
    path.write_text(text, encoding="utf-8")
    with pytest.raises(SkillsetError, match="metadata.script-categories"):
        build_lock(source_repo, "1.0.0")


@pytest.mark.parametrize(
    ("declaration", "error"),
    [
        ("  reference-categories:\n    - git-commits", None),
        ("  reference-categories:", "category reference links do not match metadata.reference-categories"),
        ("  reference-categories: []", "category reference links do not match metadata.reference-categories"),
        ("  reference-categories:\n    - unknown", "unsupported value 'unknown'"),
        (
            "  reference-categories:\n    - git-commits\n    - git-commits",
            "must be sorted and contain no duplicates",
        ),
        (
            "  reference-categories:\n    - git-commits\n    - coding-python",
            "must be sorted and contain no duplicates",
        ),
        (
            "  reference-categories:\n    - coding-python\n    - git-commits",
            "category reference links do not match metadata.reference-categories",
        ),
    ],
)
def test_skill_reference_categories(repo_root: Path, tmp_path: Path, declaration: str, error: str | None) -> None:
    """Read and validate reference categories from the explicit skill metadata key."""
    source = repo_root / "skills-src/commit-series/SKILL.md"
    target = tmp_path / "skills-src/commit-series/SKILL.md"
    target.parent.mkdir(parents=True)
    content = re.sub(
        r"  reference-categories:\n    - git-commits",
        lambda match: declaration,
        source.read_text(encoding="utf-8"),
        count=1,
    )
    target.write_text(content, encoding="utf-8")

    if error is not None:
        with pytest.raises(SkillsetError, match=re.escape(error)) as info:
            discover_skills(tmp_path, frozenset())
        assert "metadata.reference-categories" in str(info.value)
    else:
        skills = discover_skills(tmp_path, frozenset())
        assert skills[0].categories == ("git-commits",)


@pytest.mark.parametrize(
    "declarations",
    [
        "",
        "  reference-categories: []\n  domain: []\n  related-skills: []\n",
        "  reference-categories:\n  domain:\n  related-skills:\n",
        "  related-skills:\n    - software-engineer\n    - test-engineer\n",
        "  related-skills: software-engineer, test-engineer\n",
    ],
    ids=["omitted", "empty-sequences", "empty-blocks", "related-list", "legacy-related-scalar"],
)
@pytest.mark.parametrize(
    "references",
    ["", "<!-- BEGIN MANAGED CATEGORY REFERENCES -->\n<!-- END MANAGED CATEGORY REFERENCES -->\n"],
    ids=["no-managed-block", "empty-managed-block"],
)
def test_skills_accept_optional_metadata_lists(tmp_path: Path, declarations: str, references: str) -> None:
    """Accept unclassified skills without invented references or domains."""
    path = tmp_path / "skills-src/example/SKILL.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        "---\nname: example\ndescription: Example skill\nmetadata:\n"
        f'  version: "1.0.0"\n{declarations}---\n\n# Example\n\n{references}',
        encoding="utf-8",
    )

    (skill,) = discover_skills(tmp_path, frozenset())

    assert skill.name == "example"
    assert skill.categories == ()
    assert skill.domains == ()


@pytest.mark.parametrize(
    ("domains", "valid"),
    [
        (("architecture",), True),
        (("documentation",), True),
        (("engineering",), True),
        (("product-management",), True),
        (("workflow",), True),
        (("documentation", "engineering"), True),
        (("workflow-gitlab",), False),
        (("workflow-jira",), False),
        (("devops-engineering",), False),
        (("infrastructure-provisioning",), False),
        (("quality-assurance",), False),
        (("quality-engineering",), False),
        (("security-engineering",), False),
        (("software-engineering",), False),
        (("technical-documentation",), False),
        (("test-engineering",), False),
    ],
)
def test_skill_domains_use_distribution_taxonomy(tmp_path: Path, domains: tuple[str, ...], valid: bool) -> None:
    """Accept package domains and reject retired specialties as domain values."""
    path = tmp_path / "skills-src/example/SKILL.md"
    path.parent.mkdir(parents=True)
    declarations = "".join(f"    - {domain}\n" for domain in domains)
    path.write_text(
        "---\nname: example\ndescription: Example skill\nmetadata:\n"
        f'  version: "1.0.0"\n  domain:\n{declarations}---\n\n# Example\n',
        encoding="utf-8",
    )

    if valid:
        (skill,) = discover_skills(tmp_path, frozenset())
        assert skill.domains == domains
    else:
        with pytest.raises(SkillsetError, match=re.escape(f"metadata.domain: unsupported value '{domains[0]}'")):
            discover_skills(tmp_path, frozenset())


@pytest.mark.parametrize("key", ["reference-categories", "domain"])
@pytest.mark.parametrize("value", ["engineering", '"[]"', "null", "[git-commits]"])
def test_optional_skill_lists_reject_scalar_values(tmp_path: Path, key: str, value: str) -> None:
    """Reject malformed supplied lists rather than silently treating them as absent."""
    path = tmp_path / "skills-src/example/SKILL.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        "---\nname: example\ndescription: Example skill\nmetadata:\n"
        f'  version: "1.0.0"\n  {key}: {value}\n---\n\n# Example\n',
        encoding="utf-8",
    )

    with pytest.raises(SkillsetError, match=rf"metadata\.{key} must be a list"):
        discover_skills(tmp_path, frozenset())


@pytest.mark.parametrize(
    "references",
    ["<!-- BEGIN MANAGED CATEGORY REFERENCES -->\n", "<!-- END MANAGED CATEGORY REFERENCES -->\n"],
)
def test_unclassified_skill_rejects_incomplete_category_block(tmp_path: Path, references: str) -> None:
    """Omitting categories must not hide a partially authored managed block."""
    path = tmp_path / "skills-src/example/SKILL.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        "---\nname: example\ndescription: Example skill\nmetadata:\n"
        f'  version: "1.0.0"\n---\n\n# Example\n\n{references}',
        encoding="utf-8",
    )

    with pytest.raises(SkillsetError, match="missing managed category references section"):
        discover_skills(tmp_path, frozenset())


@pytest.mark.parametrize(
    ("relative", "anchor", "insertion", "reported"),
    [
        ("skills-src/commit-series/SKILL.md", "---\n", "scope: review-assurance\n", "scope"),
        ("skills-src/commit-series/SKILL.md", "metadata:\n", "  triggers: commits\n", "metadata.triggers"),
        ("skills-src/commit-series/SKILL.md", "metadata:\n", "  scope: x\n", "metadata.scope"),
        ("skills-src/commit-series/SKILL.md", "metadata:\n", "  output-format: code\n", "metadata.output-format"),
        ("skills-src/commit-series/SKILL.md", "metadata:\n", "  versoin: '1'\n", "metadata.versoin"),
        (
            "skills-src/commit-series/SKILL.md",
            "metadata:\n",
            "  categories:\n    - git-commits\n",
            "metadata.categories",
        ),
        ("references-src/languages/python.md", "---\n", 'applyTo: "**/*.py"\n', "applyTo"),
        ("profiles-src/source-code/PROFILE.md", "---\n", "scope: x\n", "scope"),
        ("profiles-src/source-code/PROFILE.md", "metadata:\n", "  triggers: x\n", "metadata.triggers"),
    ],
)
def test_validation_rejects_unsupported_frontmatter_keys(
    source_repo: Path, relative: str, anchor: str, insertion: str, reported: str
) -> None:
    """Fail on retired or misspelled frontmatter keys instead of ignoring them."""
    path = source_repo / relative
    content = path.read_text(encoding="utf-8")
    assert anchor in content
    path.write_text(content.replace(anchor, anchor + insertion, 1), encoding="utf-8")

    with pytest.raises(SkillsetError, match=re.escape(f"unsupported frontmatter key(s): {reported}")):
        build_lock(source_repo, "1.0.0")


def test_readme_lock_example_uses_catalog_categories(repo_root: Path) -> None:
    """Keep the documented lock example compatible with the catalog contract."""
    readme = (repo_root / "README.md").read_text(encoding="utf-8")
    match = re.search(r"## Lock File\n\n.*?```json\n(.*?)\n```", readme, re.DOTALL)

    assert match is not None
    example = json.loads(match.group(1))
    software_engineer = example["skills"][0]
    lock = build_lock(repo_root, "5.0.0")

    expected_categories = next(skill.categories for skill in lock.skills if skill.name == "software-engineer")
    assert tuple(software_engineer["categories"]) == expected_categories


def test_lock_validation_detects_source_drift(repo_root: Path, tmp_path: Path) -> None:
    """Reject a lock after source content changes."""
    for name in ("skills-src", "references-src", "scripts-src", "profiles-src"):
        shutil.copytree(repo_root / name, tmp_path / name)
    templates = Path(DEFAULT_PROFILE_TEMPLATE).parent
    shutil.copytree(repo_root / templates, tmp_path / templates)
    shutil.copy2(repo_root / "skillset.lock", tmp_path / "skillset.lock")
    path = tmp_path / "skills-src/software-engineer/SKILL.md"
    path.write_text(path.read_text(encoding="utf-8") + "\nDrift.\n", encoding="utf-8")

    with pytest.raises(SkillsetError, match="out of date"):
        validate_lock(tmp_path, tmp_path / "skillset.lock")


def test_source_validation_rejects_reference_collision(repo_root: Path, tmp_path: Path) -> None:
    """Reject references with duplicate installation basenames."""
    shutil.copytree(repo_root / "skills-src", tmp_path / "skills-src")
    shutil.copytree(repo_root / "references-src", tmp_path / "references-src")
    duplicate = tmp_path / "references-src/duplicate/clean-code.md"
    duplicate.parent.mkdir()
    shutil.copy2(tmp_path / "references-src/general/clean-code.md", duplicate)

    with pytest.raises(SkillsetError, match="reference basename collision"):
        validate_sources(tmp_path)


def test_source_validation_rejects_category_directory_collision(repo_root: Path, tmp_path: Path) -> None:
    """Reject source skill files that would shadow a generated reference file."""
    shutil.copytree(repo_root / "skills-src", tmp_path / "skills-src")
    shutil.copytree(repo_root / "references-src", tmp_path / "references-src")
    shadow = tmp_path / "skills-src/software-engineer/references"
    shadow.mkdir(parents=True, exist_ok=True)
    (shadow / "python.md").write_text("extra", encoding="utf-8")

    with pytest.raises(SkillsetError, match="generated reference file"):
        validate_sources(tmp_path)


@pytest.mark.parametrize(
    ("version", "level", "expected"),
    [
        ("1.2.3", "major", "2.0.0"),
        ("1.2.3", "minor", "1.3.0"),
        ("1.2.3", "patch", "1.2.4"),
    ],
)
def test_bump_version(version: str, level: str, expected: str) -> None:
    """Increment the requested semantic-version component."""
    assert bump_version(version, level) == expected


def test_bump_version_rejects_invalid_input() -> None:
    """Reject invalid versions and bump levels."""
    with pytest.raises(SkillsetError, match="invalid skill set semantic version"):
        bump_version("latest", "patch")
    with pytest.raises(UsageError, match="invalid bump level"):
        bump_version("1.0.0", "build")


def test_write_and_load_lock(repo_root: Path, tmp_path: Path) -> None:
    """Atomically write a generated lock that can be loaded again."""
    path = tmp_path / "skillset.lock"
    lock = build_lock(repo_root, "3.0.0")

    write_lock(path, lock)

    assert load_lock(path) == lock
    assert json.loads(serialize_lock(lock))["skillsetVersion"] == "3.0.0"


def test_load_lock_rejects_invalid_schema(repo_root: Path, tmp_path: Path) -> None:
    """Reject malformed JSON, unsupported lock versions, and bad profiles."""
    path = tmp_path / "skillset.lock"
    path.write_text("not json", encoding="utf-8")
    with pytest.raises(SkillsetError, match="invalid lock file"):
        load_lock(path)

    path.write_text('{"lockVersion": 1}', encoding="utf-8")
    with pytest.raises(SkillsetError, match="invalid lock schema"):
        load_lock(path)

    data = json.loads(serialize_lock(build_lock(repo_root, "1.0.0")))
    del data["profiles"]
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SkillsetError, match="invalid lock schema"):
        load_lock(path)

    data["profiles"] = [{"name": "test"}]
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SkillsetError, match=r"profiles\[0\] contains invalid"):
        load_lock(path)


@pytest.mark.parametrize("value", ["/etc/passwd", "../outside.md"])
def test_load_lock_rejects_unsafe_profile_source(repo_root: Path, tmp_path: Path, value: str) -> None:
    """Reject absolute and parent-traversing profile source paths."""
    data = json.loads((repo_root / "skillset.lock").read_text(encoding="utf-8"))
    data["profiles"][0]["source"] = value
    path = tmp_path / "skillset.lock"
    path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(SkillsetError, match=r"profiles\[0\]\.source"):
        load_lock(path)


@pytest.mark.parametrize("entry", ["files", "references"])
@pytest.mark.parametrize("field", ["source", "target"])
@pytest.mark.parametrize("value", ["/etc/passwd", "../outside.md", "a/../../b.md"])
def test_load_lock_rejects_unsafe_entry_paths(
    repo_root: Path, tmp_path: Path, entry: str, field: str, value: str
) -> None:
    """Reject absolute and parent-traversing paths in lock file entries."""
    data = json.loads((repo_root / "skillset.lock").read_text(encoding="utf-8"))
    index = next(index for index, skill in enumerate(data["skills"]) if skill[entry])
    data["skills"][index][entry][0][field] = value
    path = tmp_path / "skillset.lock"
    path.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(SkillsetError, match=rf"skills\[{index}\]\.{entry}\.{field}") as info:
        load_lock(path)
    assert value in str(info.value)
