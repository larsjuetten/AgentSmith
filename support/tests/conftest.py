"""Shared fixtures for repository support tests."""

from pathlib import Path

import pytest


@pytest.fixture
def repo_root() -> Path:
    """Return the repository root under test."""
    return Path(__file__).resolve().parents[2]
