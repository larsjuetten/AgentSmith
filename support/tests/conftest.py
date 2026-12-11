"""Shared fixtures for repository support tests."""

import shutil
from collections.abc import Callable
from pathlib import Path

import pytest
from skillset_support.catalog import DEFAULT_PROFILE_TEMPLATE
from skillset_support.frontmatter import Frontmatter, parse_frontmatter


@pytest.fixture
def repo_root() -> Path:
    """Return the repository root under test."""
    return Path(__file__).resolve().parents[2]


@pytest.fixture
def skill_sources(repo_root: Path) -> dict[str, Frontmatter]:
    """Parse every source skill's frontmatter, keyed by skill name, independent of the lock."""
    return {path.parent.name: parse_frontmatter(path) for path in sorted((repo_root / "skills-src").glob("*/SKILL.md"))}


@pytest.fixture
def profile_sources(repo_root: Path) -> dict[str, Frontmatter]:
    """Parse every source profile's frontmatter, keyed by profile name, independent of the lock."""
    return {
        path.parent.name: parse_frontmatter(path) for path in sorted((repo_root / "profiles-src").glob("*/PROFILE.md"))
    }


@pytest.fixture
def skill_union(profile_sources: dict[str, Frontmatter]) -> Callable[[list[str]], list[str]]:
    """Return the skills of selected profiles: profiles by name, skills in first-seen order."""

    def union(names: list[str]) -> list[str]:
        skills = (skill for name in sorted(names) for skill in profile_sources[name].items("skills", metadata=True))
        return list(dict.fromkeys(skills))

    return union


@pytest.fixture
def source_repo(repo_root: Path, tmp_path: Path) -> Path:
    """Copy release sources and template assets into an isolated repository."""
    root = tmp_path / "repository"
    for name in ("skills-src", "references-src", "scripts-src", "profiles-src"):
        shutil.copytree(repo_root / name, root / name)
    template = Path(DEFAULT_PROFILE_TEMPLATE)
    shutil.copytree(repo_root / template.parent, root / template.parent)
    shutil.copy2(repo_root / "skillset.lock", root / "skillset.lock")
    return root
