---
name: agent-transparency
description: Agent instructions for session-scoped transparency logging.
metadata:
  version: "1.0.0"
  skills:
    - agent-transparency-logging
---

# Agent Transparency Instructions

## Skills

Load the matching skill before you start a task in this directory:

<!-- BEGIN MANAGED SKILL REFERENCES -->
<!-- END MANAGED SKILL REFERENCES -->

## Working Rules

- Follow the `agent-transparency-logging` contract for session event records.
- Record only actions that actually occurred. Report skills and references
  only when their activation or loading is visible; do not report merely
  available skills or references.
- The host owns the stable logical session ID and authoritative
  `session.started`, `model.changed`, and `session.ended` events. Preserve the
  ID across model changes and context compaction; do not invent host-only
  events or claim visibility into them.
- Report each observed MCP invocation by server, tool, and purpose. Never
  record tool arguments, credentials, secrets, or sensitive outputs.
- Prefer the host's dedicated logging stream. Use the documented JSONL
  conversation fallback only when no dedicated stream is available, and never
  let logging failure disrupt the task.
- The host's default stream is the per-session file
  `${XDG_STATE_HOME:-$HOME/.local/state}/agent-transparency/sessions/<session_id>.jsonl`,
  unless host configuration or `AGENT_TRANSPARENCY_LOG_DIR` overrides it. Do
  not choose or create log files yourself, and never write transparency logs
  into this workspace.
