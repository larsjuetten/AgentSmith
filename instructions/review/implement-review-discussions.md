---
description: "Criticality definitions, skill mapping, and resolution policy for implementing GitLab MR review discussions."
applyTo: "**"
categories:
  - development
  - review
---
# Implement Review Discussion Findings

Reference for resolving code review feedback from GitLab merge request discussions. The
operational workflow lives in the `gitlab-mr-resolve` skill and the `/gitlab-mr-resolve`
prompt; this instruction defines the **criticality levels**, the **skill mapping**, and the
**resolution policy** those workflows depend on. See the **telecontext-gitlab-workflow**
instructions for the MCP API reference.

## Criticality Levels

Severity is parsed from the prefix of each discussion's initial note and drives priority.

- **BLOCKING** (priority 1) — Prevents merge; breaks functionality, correctness, policy, or
  security. Fix before the MR can be approved.
- **Major** (priority 2) — Significant quality or coverage gap that should be fixed before
  merge but does not itself break functionality. **Missing unit tests for new or changed code,
  or test coverage below 80%, are a Major finding.**
- **Minor** (priority 3) — Improves quality but does not block merge. May be fixed in the same
  MR or deferred to a follow-up by agreement.
- **Enhancement** (priority 4) — Nice-to-have for a future iteration. Lowest priority; batch
  related items where practical.

Sort unresolved discussions by priority, then by file path, then by line number. Always read
the **full thread** (all notes, oldest to newest) — reviewers frequently add clarifications,
acceptance checks, or note that work has already started.

## Decision Gate

Before changing code for a selected discussion, present the user with either the reviewer's
explicit proposal from the thread, or at least two implementation alternatives with short
trade-offs (risk, complexity, compatibility). Implement only the approach the user selects.

## Skill Mapping

Map the issue type to the implementing skill:

| Issue type               | Primary skill                      | Supporting             |
| ------------------------ | ---------------------------------- | ---------------------- |
| Syntax/parsing error     | (edit directly)                    | code-reviewer (verify) |
| Missing test coverage    | test-engineer                      | language-specific      |
| Incomplete documentation | tech-writer                        | code-reviewer          |
| Code quality / refactor  | code-reviewer                      | language-specific      |
| Security vulnerability   | security-reviewer                  | code-reviewer          |
| Architecture / design    | cloud-architect                    | tech-writer            |
| Configuration / CI       | devops-engineer                    | language-specific      |
| Language best practice   | python-developer, cli-developer, … | code-reviewer          |

## Completion and Resolution Policy

After implementing and verifying a fix:

1. **Post a completion note** on the discussion thread with
   `gitlab_merge_request_discussion_note_add`, referencing the commit and summarizing what
   changed and how it was verified. Address every requirement raised in the thread.
2. **Resolve the thread** with `gitlab_merge_request_discussion_resolve(resolved: true)` — but
   **only after explicit user confirmation** for that discussion. Never resolve threads in
   bulk automatically. If the user prefers to verify and resolve manually in the GitLab UI,
   post the completion note and stop.

This keeps a human in the loop for the quality gate while still allowing programmatic
resolution once the fix is confirmed.

## Related Resources

- the **telecontext-gitlab-workflow** instructions — MCP API reference
- the `gitlab-mr-resolve` skill — resolution workflow
- the `gitlab-mr-review` skill — produces the discussions this workflow resolves
- the `/gitlab-mr-resolve` prompt — launcher for the resolution workflow
