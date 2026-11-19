# Session Transparency Contract 1.0

## Purpose

This contract defines eight event types for recording agent activity,
including delegated subagents, as JSONL. Every record is a JSON object with
`schema_version`, `timestamp`, `session_id`, `event`, and `details`, and an
optional `agent_id`. Validate each object independently against
[`../schema/session-event.schema.json`](../schema/session-event.schema.json).
See [`../examples/session-events.jsonl`](../examples/session-events.jsonl) for
one valid record of every event type.

## Common Fields

| Field | Requirement | Meaning |
| --- | --- | --- |
| `schema_version` | Required; `1.0` | Version of this event contract. |
| `timestamp` | Required; ISO 8601 UTC | Time the action occurred. |
| `session_id` | Required; non-empty string | Opaque logical-session ID assigned by the host. |
| `agent_id` | Optional; non-empty string | Subagent that performed the action. Omit it for the main agent. |
| `event` | Required; one of the eight defined values | Event type. |
| `details` | Required; event-specific object | Event payload defined below. |

All common fields except `agent_id` are required. No optional event-specific
fields are defined in version 1.0. A schema field that permits `null` uses it only when the
corresponding metadata is genuinely unavailable. Do not guess or fabricate
values. Unknown fields are rejected.

## Event Payloads

| Event | Required `details` fields | Emitter and semantics |
| --- | --- | --- |
| `session.started` | `model` | Host emits once when the logical session starts. `model` is the active model identifier or `null` if unavailable. |
| `skill.loaded` | `name`, `source`, `purpose` | Emit when a skill is actually activated. Do not report skills that were only available. |
| `skill.references_loaded` | `skill`, `references` | Emit for the reference files actually loaded for that skill. The list is non-empty and contains paths or identifiers, not merely available references. |
| `model.changed` | `old_model`, `new_model` | Host emits only for an actual model change. Values are identifiers or `null` when the host verifies the change but cannot expose one of the identifiers. |
| `mcp.tool_invoked` | `server`, `tool`, `purpose` | Emit once for each actual MCP invocation, including its server and tool identity and a brief purpose. Never include arguments or sensitive output. |
| `subagent.started` | `agent_id`, `parent_agent_id`, `agent_type`, `model`, `purpose` | Host emits once when it starts a delegated subagent. `parent_agent_id` is the delegating subagent or `null` for the main agent; `model` is `null` if unavailable. `purpose` is a brief summary, never the delegated prompt. |
| `subagent.ended` | `agent_id`, `outcome` | Host emits once when that subagent finishes; outcome is `completed`, `interrupted`, or `failed`. Never include the subagent's result. |
| `session.ended` | `outcome` | Host emits once when the logical session ends; outcome is `completed`, `interrupted`, or `failed`. |

## Session Identity And Host Responsibilities

The host or harness creates a stable `session_id` and propagates it to every
event for that logical session. Keep it unchanged across model switches and
context compaction. Do not derive it from user content, credentials, or other
sensitive data.

The host is authoritative for session start, session end, and model changes.
It must capture host-controlled events that the agent cannot observe. Agent
instructions must not imply that the agent can see those events. The agent may
report a host event only when the host explicitly provides verified event
metadata.

The agent reports only visible, actual skill activation, reference loading,
and MCP invocations. It must not infer skill or reference loading from bundle
availability. Emit events when actions occur, with no duplicate record for one
action. A logging failure must not disrupt agent operation.

## Subagents

A subagent is a delegated agent run inside the same logical session. It shares
the parent's `session_id`; it does not start a new session, and its lifecycle
does not emit `session.started` or `session.ended`.

The host assigns each subagent an opaque `agent_id` that is unique within the
session and is not derived from the delegated prompt or other sensitive data.
The host is authoritative for `subagent.started` and `subagent.ended`, because
it performs the delegation and observes completion. Emit `subagent.started`
before any event attributed to that subagent, and `subagent.ended` exactly once
after its last attributed event. A delegating agent must not emit these events
itself unless the host provides verified metadata.

Records of actions a subagent performs, such as `skill.loaded`,
`skill.references_loaded`, and `mcp.tool_invoked`, carry that subagent's
`agent_id` as a top-level field. Records without `agent_id` belong to the main
agent. Nested delegation is expressed through `parent_agent_id`, so the
delegation tree can be reconstructed from the log. Session-wide host events
(`session.started`, `model.changed`, and `session.ended`) omit `agent_id`; a
subagent's model is reported in its `subagent.started` record.

Subagent records go to the same per-session stream as all other events. Never
log the delegated prompt, the subagent's instructions, its intermediate
reasoning, or its returned result.

## Transport And Privacy

Prefer a dedicated logging stream separate from conversational output. The
host should own that stream and capture events the model cannot observe. If no
dedicated channel exists, JSONL in the conversation is the fallback: place
each record as one JSON object on its own line in a `jsonl` code block. The
code fence is presentation only and is not part of the JSONL data.

### Default Log Location

The default dedicated stream is one append-only JSONL file per logical
session, stored outside the workspace in a per-user state directory:

```text
${XDG_STATE_HOME:-$HOME/.local/state}/agent-transparency/sessions/<session_id>.jsonl
```

| Platform | Default directory |
| --- | --- |
| Linux | `$XDG_STATE_HOME/agent-transparency/sessions/`, or `~/.local/state/agent-transparency/sessions/` when the variable is unset |
| macOS | `~/Library/Logs/agent-transparency/sessions/` |
| Windows | `%LOCALAPPDATA%\agent-transparency\sessions\` |

The host resolves the location in this order and uses the first match:

1. An explicit host configuration setting.
2. The `AGENT_TRANSPARENCY_LOG_DIR` environment variable, naming the
   directory that receives `<session_id>.jsonl`.
3. A host-provided per-session state directory, if the host has one. Write
   `transparency.jsonl` there, for example
   `~/.copilot/session-state/<session_id>/transparency.jsonl`.
4. The platform default above.
5. The JSONL conversation fallback, only when no location is writable.

Storing the log outside the workspace prevents accidental commits. Because
`session_id` is stable across model switches and context compaction, every
record of one logical session lands in one file, and concurrent sessions never
share a file.

The host owns the file and must follow these rules:

- Create missing directories with mode `0700` and log files with mode `0600`,
  or the platform equivalent restricted to the current user.
- Append records only; never rewrite or truncate earlier lines.
- Write each record as one complete line terminated by `\n`.
- Use `session_id` as a file name only when it contains no path separator,
  `..` sequence, or control character. Otherwise, use a file-name-safe
  derivation, such as its SHA-256 hex digest, and keep the original value
  inside each record.
- When a write fails, warn once and continue the task without blocking
  retries.
- Version 1.0 defines no retention or rotation; the host or user manages
  cleanup.

The agent neither chooses nor creates the log path. When the host offers no
dedicated stream, the agent uses the conversation fallback and does not write
log files itself.

Log only the metadata required by the schema and a concise, non-sensitive
purpose. Never log MCP arguments, delegated subagent prompts or results, credentials, secrets, private tool output,
or other sensitive data. Do not copy conversation contents into event details.
