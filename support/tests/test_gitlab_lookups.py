"""Exercise the bundled read-only glab helpers without accessing GitLab."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

MR_HELPER = "lookup-mr.sh"
DISCUSSION_HELPER = "lookup-discussions.sh"
ISSUE_HELPER = "lookup-issues.sh"


@pytest.fixture
def glab_log(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Put a recording glab stub on PATH, preserving its output and status."""
    executable = tmp_path / "glab"
    log = tmp_path / "arguments.json"
    executable.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "from pathlib import Path\n"
        "Path(os.environ['GLAB_TEST_LOG']).write_text(json.dumps(sys.argv[1:]))\n"
        "print(os.environ.get('GLAB_TEST_OUTPUT', '[]'))\n"
        "if os.environ.get('GLAB_TEST_STATUS'):\n"
        "    print('GitLab request failed', file=sys.stderr)\n"
        "sys.exit(int(os.environ.get('GLAB_TEST_STATUS', '0')))\n",
        encoding="utf-8",
    )
    executable.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("GLAB_TEST_LOG", str(log))
    return log


@pytest.mark.parametrize(
    ("helper", "arguments", "endpoint", "fields"),
    [
        (MR_HELPER, ["17"], "merge_requests/17", []),
        (MR_HELPER, ["17", "diffs"], "merge_requests/17/diffs", []),
        (MR_HELPER, ["17", "discussions"], "merge_requests/17/discussions", []),
        (MR_HELPER, ["17", "pipelines"], "merge_requests/17/pipelines", []),
        (DISCUSSION_HELPER, ["17"], "merge_requests/17/discussions", []),
        (ISSUE_HELPER, [], "issues", []),
        (
            ISSUE_HELPER,
            ["state=all", "labels=one,two", "search=literal $(no-command); & text"],
            "issues",
            [
                "--raw-field",
                "state=all",
                "--raw-field",
                "labels=one,two",
                "--raw-field",
                "search=literal $(no-command); & text",
            ],
        ),
    ],
)
def test_lookups_use_explicit_host_paginated_get_and_preserve_json(
    repo_root: Path,
    glab_log: Path,
    monkeypatch: pytest.MonkeyPatch,
    helper: str,
    arguments: list[str],
    endpoint: str,
    fields: list[str],
) -> None:
    """Delegate pagination to glab without filtering away discussion metadata."""
    payload = '[{"notes":[{"id":1,"system":false}],"resolved":true},{"resolved":false}]'
    monkeypatch.setenv("GLAB_TEST_OUTPUT", payload)
    result = subprocess.run(
        ["bash", str(repo_root / "scripts-src/gitlab-cli" / helper), "gitlab.example.com:8443", "123", *arguments],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout == payload + "\n"
    assert json.loads(glab_log.read_text()) == [
        "api",
        "--hostname",
        "gitlab.example.com:8443",
        "--method",
        "GET",
        "--paginate",
        f"projects/123/{endpoint}",
        *fields,
    ]


@pytest.mark.parametrize("helper", [MR_HELPER, DISCUSSION_HELPER, ISSUE_HELPER])
@pytest.mark.parametrize("project_id", ["", "0", "-1", "group/project", "12?state=closed"])
def test_lookups_reject_invalid_project_without_request(
    repo_root: Path, glab_log: Path, helper: str, project_id: str
) -> None:
    """Reject ambiguous IDs and endpoint injection before invoking glab."""
    arguments = ["17"] if helper != ISSUE_HELPER else []
    result = subprocess.run(
        ["bash", str(repo_root / "scripts-src/gitlab-cli" / helper), "gitlab.example.com", project_id, *arguments],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "Usage:" in result.stderr
    assert not glab_log.exists()


@pytest.mark.parametrize(
    ("helper", "arguments"),
    [
        (MR_HELPER, []),
        (MR_HELPER, ["host", "123", "0"]),
        (MR_HELPER, ["host", "123", "17", "merge"]),
        (MR_HELPER, ["host", "123", "17", "details", "extra"]),
        (DISCUSSION_HELPER, ["host", "123", "17", "extra"]),
        (DISCUSSION_HELPER, ["host", "123", "no-iid"]),
        (ISSUE_HELPER, ["host", "123", "--method=POST"]),
        (ISSUE_HELPER, ["host", "123", "state"]),
        (ISSUE_HELPER, ["host", "123", "page=2"]),
        (ISSUE_HELPER, ["host", "123", "per_page=1"]),
    ],
)
def test_lookups_reject_invalid_arguments(repo_root: Path, glab_log: Path, helper: str, arguments: list[str]) -> None:
    """Do not allow unsupported lookups, writes, or pagination overrides."""
    result = subprocess.run(
        ["bash", str(repo_root / "scripts-src/gitlab-cli" / helper), *arguments],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert result.stderr
    assert not glab_log.exists()


@pytest.mark.parametrize("helper", [MR_HELPER, DISCUSSION_HELPER, ISSUE_HELPER])
def test_lookups_surface_glab_failures(
    repo_root: Path, glab_log: Path, monkeypatch: pytest.MonkeyPatch, helper: str
) -> None:
    """Preserve glab's failure status and diagnostic instead of returning success."""
    monkeypatch.setenv("GLAB_TEST_STATUS", "4")
    arguments = ["17"] if helper != ISSUE_HELPER else []
    result = subprocess.run(
        ["bash", str(repo_root / "scripts-src/gitlab-cli" / helper), "gitlab.example.com", "123", *arguments],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 4
    assert "GitLab request failed" in result.stderr
    assert glab_log.exists()
