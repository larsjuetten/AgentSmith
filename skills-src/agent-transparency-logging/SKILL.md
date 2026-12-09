---
name: agent-transparency-logging
description: Define and validate session-scoped agent transparency events. Use when instrumenting coding agents or hosts, reporting loaded skills and references, recording MCP calls or subagent delegation, or defining session JSONL logging contracts.
metadata:
  version: "1.1.1"
  domain:
    - engineering
  reference-categories: []
  related-skills: []
---

# Agent Transparency Logging

Define or implement a consistent, machine-readable transparency contract for
coding agents and their hosts. The contract is versioned JSONL: one JSON object
per line, with each record independently validated by
[the Draft 2020-12 schema](./schema/session-event.schema.json). The normative
event and transport details are in
[the transparency contract](./contract/transparency-contract.md), with
[valid examples](./examples/session-events.jsonl).

## Responsibilities

- The host creates and propagates a stable `session_id` for the logical
  session, retaining it across model switches and context compaction.
- The host emits authoritative `session.started`, `model.changed`, and
  `session.ended` records, including model changes invisible to the agent.
- An agent reports a skill or reference only when it actually observed that
  skill being activated or that file being loaded. Do not report the available
  skill catalog as loaded context.
- The host emits `subagent.started` and `subagent.ended` for each delegated
  subagent, assigns it an opaque `agent_id` within the same `session_id`, and
  records the delegating agent as `parent_agent_id`. Actions a subagent
  performs carry its `agent_id`; records without one belong to the main agent.
- Report each observed MCP invocation with its server, tool, and purpose.
  Never record tool arguments, credentials, secrets, or sensitive output.
- Emit one event for each actual action and do not duplicate records.
- Prefer a dedicated logging stream separate from conversational output. If
  none exists, use the JSONL conversation fallback described in the contract.
- By default, the host appends to one file per session outside the workspace:
  `${XDG_STATE_HOME:-$HOME/.local/state}/agent-transparency/sessions/<session_id>.jsonl`.
  Host configuration or `AGENT_TRANSPARENCY_LOG_DIR` overrides the directory.
  The contract defines platform defaults, permissions, and file-name safety.
- Use `null` only for genuinely unavailable metadata. Never guess identifiers,
  fabricate events, or let logging failures disrupt agent operation.

## Workflow

1. Establish which event sources are controlled by the host and which actions
   are visible to the agent.
2. Keep the logical session identifier and host-only lifecycle events under
   harness control.
3. Emit the matching event when an observable action occurs; omit events for
   actions that did not occur.
4. Validate every serialized record against the bundled schema and preserve
   the one-object-per-line JSONL format.
5. Keep logging separate from normal output when possible, and exclude
   sensitive data regardless of transport.

## Constraints

- Do not infer skill activation from availability, or reference loading from
  presence in an installed bundle.
- Do not ask the agent to assert host-controlled model or session events it
  cannot observe.
- Do not put MCP arguments or other sensitive values in `details`.
- Do not log a subagent's delegated prompt, instructions, or returned result,
  and do not start a new session for a subagent.
- Do not write transparency logs into the workspace or repository. The host,
  not the agent, resolves the log path.
