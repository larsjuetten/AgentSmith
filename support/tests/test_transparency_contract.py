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
        "subagent.started",
        "subagent.ended",
        "session.ended",
    }
    subagent_ids = {record["details"]["agent_id"] for record in records if record["event"] == "subagent.started"}
    attributed = {record["agent_id"] for record in records if "agent_id" in record}
    assert attributed
    assert attributed <= subagent_ids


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


def _record(event: str, details: dict[str, object], **fields: object) -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "timestamp": "2026-01-15T10:00:00Z",
        "session_id": "example-session",
        "event": event,
        "details": details,
        **fields,
    }


STARTED = {
    "agent_id": "agent-1",
    "parent_agent_id": None,
    "agent_type": "explore",
    "model": None,
    "purpose": "Survey the repository layout.",
}


@pytest.mark.parametrize(
    "record",
    [
        _record("subagent.started", STARTED),
        _record("subagent.started", {**STARTED, "parent_agent_id": "agent-0", "model": "example-model"}),
        _record("subagent.ended", {"agent_id": "agent-1", "outcome": "failed"}),
        _record("mcp.tool_invoked", {"server": "example", "tool": "read", "purpose": "Read."}, agent_id="agent-1"),
    ],
    ids=["started-by-main", "nested-started", "ended", "attributed-event"],
)
def test_schema_accepts_subagent_records(transparency_schema: dict[str, object], record: dict[str, object]) -> None:
    """Accept subagent lifecycle records and events attributed to a subagent."""
    Draft202012Validator(transparency_schema, format_checker=FormatChecker()).validate(record)


@pytest.mark.parametrize(
    "record",
    [
        _record("subagent.started", {**STARTED, "prompt": "must-not-be-logged"}),
        _record("subagent.started", {key: value for key, value in STARTED.items() if key != "parent_agent_id"}),
        _record("subagent.started", {**STARTED, "agent_id": ""}),
        _record("subagent.ended", {"agent_id": "agent-1", "outcome": "unknown"}),
        _record("subagent.ended", {"agent_id": "agent-1", "outcome": "completed", "result": "secret output"}),
        _record("session.ended", {"outcome": "completed"}, agent_id=""),
        _record("session.ended", {"outcome": "completed"}, agent_id=None),
    ],
    ids=["prompt", "missing-parent", "empty-id", "bad-outcome", "result", "empty-attribution", "null-attribution"],
)
def test_schema_rejects_invalid_subagent_records(
    transparency_schema: dict[str, object], record: dict[str, object]
) -> None:
    """Reject incomplete subagent records, delegated prompts, results, and empty attribution."""
    with pytest.raises(ValidationError):
        Draft202012Validator(transparency_schema, format_checker=FormatChecker()).validate(record)
