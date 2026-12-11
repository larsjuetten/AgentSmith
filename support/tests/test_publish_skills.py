"""Integration tests for release-only skill package commits."""

import os
import subprocess
from pathlib import Path

import pytest


def _git(directory: Path, *args: str) -> str:
    git_dir = [f"--git-dir={directory}"] if (directory / "objects").is_dir() else []
    result = subprocess.run(["git", *git_dir, *args], cwd=directory, check=True, capture_output=True, text=True)
    return result.stdout.strip()


@pytest.fixture
def release_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, Path]:
    """Create an isolated source repository and a fake GitHub CLI."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    remote = tmp_path / "remote.git"
    remote.mkdir()
    _git(remote, "init", "--bare", "--quiet")
    source = tmp_path / "source"
    source.mkdir()
    _git(source, "init", "--quiet", "--initial-branch=main")
    _git(source, "config", "user.name", "Test")
    _git(source, "config", "user.email", "test@example.invalid")
    (source / ".gitignore").write_text("/skills/\n", encoding="utf-8")
    (source / "source.txt").write_text("source\n", encoding="utf-8")
    _git(source, "add", ".gitignore", "source.txt")
    _git(source, "commit", "--quiet", "-m", "source")
    _git(source, "remote", "add", "origin", str(remote))
    _git(source, "push", "--quiet", "origin", "HEAD:refs/heads/main")

    tools = tmp_path / "bin"
    tools.mkdir()
    gh = tools / "gh"
    gh.write_text(
        """#!/usr/bin/env bash
set -eu
case "$1" in
  skill) test "$2" = publish && test "$3" = --dry-run ;;
  api) cat "$MOCK_RELEASES" ;;
  release)
    test "$2" = create
    if [[ "${FAIL_RELEASE:-}" == 1 ]]; then echo "release failed" >&2; exit 1; fi
    echo "$3" >> "$MOCK_RELEASES"
    ;;
  *) exit 1 ;;
esac
""",
        encoding="utf-8",
    )
    gh.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tools}{os.pathsep}{os.environ['PATH']}")
    releases = tmp_path / "releases"
    releases.touch()
    monkeypatch.setenv("MOCK_RELEASES", str(releases))
    monkeypatch.setenv("GITHUB_REPOSITORY", "example/skills")
    monkeypatch.setenv("GITHUB_SHA", _git(source, "rev-parse", "HEAD"))
    return remote, source, releases


def _checkout(remote: Path, directory: Path, content: str = "rendered\n") -> Path:
    subprocess.run(
        ["git", "clone", "--quiet", "--branch", "main", str(remote), str(directory)],
        check=True,
        capture_output=True,
        text=True,
    )
    skills = directory / "skills"
    skills.mkdir()
    (skills / ".skillset-render").write_text("skillset 1.0.0\n", encoding="utf-8")
    package = skills / "engineering/skills/example"
    package.mkdir(parents=True)
    (package / "SKILL.md").write_text(content, encoding="utf-8")
    script = package / "run.sh"
    script.write_text("#!/bin/sh\n", encoding="utf-8")
    script.chmod(0o755)
    return directory


def _publish(repo_root: Path, checkout: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(repo_root / "support/bin/publish-skills"), "v1.0.0"],
        cwd=checkout,
        capture_output=True,
        text=True,
    )


def test_release_commit_retry_and_conflicting_tag(
    release_repo: tuple[Path, Path, Path],
    repo_root: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resume a partial release without overwriting a different package tree."""
    remote, source, releases = release_repo
    source_sha = _git(source, "rev-parse", "HEAD")
    first = _checkout(remote, tmp_path / "first")
    monkeypatch.setenv("FAIL_RELEASE", "1")

    result = _publish(repo_root, first)
    assert result.returncode != 0
    assert "release failed" in result.stderr
    release_sha = _git(remote, "rev-parse", "refs/tags/v1.0.0")
    assert _git(remote, "rev-parse", f"{release_sha}^") == source_sha
    assert _git(remote, "rev-parse", "refs/heads/main") == source_sha
    assert _git(remote, "show", f"{release_sha}:skills/engineering/skills/example/SKILL.md") == "rendered"
    assert _git(remote, "ls-tree", release_sha, "skills/engineering/skills/example/run.sh").startswith("100755 ")

    monkeypatch.delenv("FAIL_RELEASE")
    retry = _checkout(remote, tmp_path / "retry")
    assert _publish(repo_root, retry).returncode == 0
    assert releases.read_text(encoding="utf-8") == "v1.0.0\n"
    assert _git(remote, "rev-parse", "refs/tags/v1.0.0") == release_sha

    completed = _checkout(remote, tmp_path / "completed")
    assert _publish(repo_root, completed).returncode == 0
    assert releases.read_text(encoding="utf-8") == "v1.0.0\n"

    conflict = _checkout(remote, tmp_path / "conflict", "different\n")
    result = _publish(repo_root, conflict)
    assert result.returncode != 0
    assert "different release commit" in result.stderr
    assert _git(remote, "rev-parse", "refs/tags/v1.0.0") == release_sha

    (source / "source.txt").write_text("new source\n", encoding="utf-8")
    _git(source, "add", "source.txt")
    _git(source, "commit", "--quiet", "-m", "new source")
    _git(source, "push", "--quiet", "origin", "HEAD:refs/heads/main")
    monkeypatch.setenv("GITHUB_SHA", _git(source, "rev-parse", "HEAD"))
    changed_source = _checkout(remote, tmp_path / "changed-source")
    result = _publish(repo_root, changed_source)
    assert result.returncode != 0
    assert "different release commit" in result.stderr
    assert _git(remote, "rev-parse", "refs/tags/v1.0.0") == release_sha
