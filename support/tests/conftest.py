"""Shared fixtures for repository support tests."""

import shutil
from pathlib import Path

import pytest
from skillset_support.catalog import DEFAULT_PROFILE_TEMPLATE


@pytest.fixture
def repo_root() -> Path:
    """Return the repository root under test."""
    return Path(__file__).resolve().parents[2]


@pytest.fixture
def source_repo(repo_root: Path, tmp_path: Path) -> Path:
    """Copy release sources and template assets into an isolated repository."""
    root = tmp_path / "repository"
    for name in ("skills-src", "references-src", "profiles-src"):
        shutil.copytree(repo_root / name, root / name)
    template = Path(DEFAULT_PROFILE_TEMPLATE)
    shutil.copytree(repo_root / template.parent, root / template.parent)
    shutil.copy2(repo_root / "skillset.lock", root / "skillset.lock")
    return root
