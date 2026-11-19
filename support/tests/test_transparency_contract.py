"""Validate the bundled session transparency schema and JSONL examples."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker, ValidationError


@pytest.fixture
def transparency_schema(repo_root: Path) -> dict[str, object]:
    """Load and meta-validate the bundled Draft 2020-12 schema."""
    schema_path = repo_root / "skills-src/agent-transparency-logging/schema/session-event.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


def test_each_jsonl_example_validates_and_covers_all_events(
    repo_root: Path, transparency_schema: dict[str, object]
) -> None:
    """Require each independent example to validate and every event to appear."""
    examples_path = repo_root / "skills-src/agent-transparency-logging/examples/session-events.jsonl"
    records = [json.loads(line) for line in examples_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    validator = Draft202012Validator(transparency_schema, format_checker=FormatChecker())

    for record in records:
        validator.validate(record)

    assert {record["event"] for record in records} == {
        "session.started",
        "skill.loaded",
        "skill.references_loaded",
        "model.changed",
        "mcp.tool_invoked",
        "session.ended",
    }


def test_schema_rejects_missing_event_fields_and_tool_arguments(
    transparency_schema: dict[str, object],
) -> None:
    """Reject incomplete event payloads and MCP arguments."""
    validator = Draft202012Validator(transparency_schema, format_checker=FormatChecker())
    missing_purpose = {
        "schema_version": "1.0",
        "timestamp": "2026-01-15T10:00:00Z",
        "session_id": "example-session",
        "event": "mcp.tool_invoked",
        "details": {"server": "example", "tool": "read"},
    }
    sensitive_arguments = {
        **missing_purpose,
        "details": {
            "server": "example",
            "tool": "read",
            "purpose": "Read a file.",
            "arguments": {"token": "must-not-be-logged"},
        },
    }

    with pytest.raises(ValidationError):
        validator.validate(missing_purpose)
    with pytest.raises(ValidationError):
        validator.validate(sensitive_arguments)
