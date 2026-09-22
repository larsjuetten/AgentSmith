---
name: gitlab-mr-resolve
description: Resolve code review findings from GitLab MR discussions — fetch discussions, prioritize by criticality, gate on user decision, implement fixes via mapped skills, post completion notes, and resolve threads.
metadata:
  version: "1.1.0"
  domain:
    - review-operations
  categories:
    - development
    - review
  triggers: merge request discussions, review feedback resolution, blocking issue fixes, discussion workflow, gitlab review implementation
  scope: review-implementation
  output-format: implementation-and-resolution-notes
  related-skills: gitlab-mr-review, code-reviewer, test-engineer, security-reviewer, tech-writer
skills:
  - gitlab_merge_request_discussion_list
  - gitlab_merge_request_discussion_note_add
  - gitlab_merge_request_discussion_resolve
applyTo:
  - When resolving review feedback from merge requests
  - When implementing fixes for BLOCKING, Major, Minor, or Enhancement issues
  - When marking MR discussions as resolved
---

# GitLab MR Resolve

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Development guidance](./references/development.md)
- [Review guidance](./references/review.md)

<!-- END MANAGED CATEGORY REFERENCES -->

Implement and close out review feedback captured as GitLab MR discussions. This is the
counterpart to the `gitlab-mr-review` skill; the `/gitlab-mr-resolve` prompt launches it.

## What This Skill Does

1. Fetches all discussions from the target MR.
2. Prioritizes them by criticality (BLOCKING → Minor → Enhancement).
3. Presents a prioritized selection to the user.
4. Gates on a user decision about the approach before writing code.
5. Implements each fix using the appropriate mapped skill.
6. Reviews the local changes with the user and gets explicit acceptance.
7. Creates a conventional commit for the accepted fix.
8. Posts a completion note citing the commit SHA and resolves the thread (with user confirmation).

## Tooling Policy

- Use **only** Telecontext-Gitlab MCP tools for discussion lookup, notes, and resolution.
- See the **telecontext-gitlab-workflow** instructions for the full MCP API reference and the
  **implement-review-discussions** instructions for criticality definitions and resolution
  policy.

## Workflow

### 1. Fetch Discussions

```
gitlab_merge_request_discussion_list(projectId, mergeRequestIid, resolved: false)
```

Each discussion contains `id`, `notes[]` (full thread), `resolved`, and `resolvable`.

### 2. Prioritize

Parse the severity from each discussion's initial note and sort:

- `**BLOCKING**` → Priority 1 (must fix before merge)
- `**Major**` → Priority 2 (significant gap; missing unit tests or <80% coverage are Major)
- `**Minor**` → Priority 3 (quality improvement)
- `**Enhancement**` → Priority 4 (future work)

Always read the **full thread** (oldest to newest) for requirements and clarifications, not
just the first note.

### 3. Present Selection

Show the prioritized list grouped by severity with checkboxes, and let the user pick items to
work (one at a time). Support filtering by `criticality:blocking`, `file:<name>`, or
`resolved:false`.

```
📋 MR !3 — 5 findings

BLOCKING (1)
  ☐ prompts/implement/implement-feature.prompt.md:20 — stray backtick breaks list
Minor (2)
  ☐ instructions/languages/shell.md — add testing section
  ☐ prompts/plan/plan-feature.prompt.md:24 — standardize output path
Enhancement (1)
  ☐ all instruction/prompt files — add cross-reference links
```

### 4. Decision Gate (Required Before Coding)

For the selected discussion, present either:

- the reviewer's explicit proposal from the thread, or
- at least two implementation alternatives with short trade-offs.

Proceed only after the user picks a concrete approach.

### 5. Map to a Skill and Implement

| Issue type          | Primary skill      | Supporting             |
| ------------------- | ------------------ | ---------------------- |
| Syntax error        | (edit directly)    | code-reviewer (verify) |
| Missing tests       | test-engineer      | language-specific      |
| Documentation gap   | tech-writer        | code-reviewer          |
| Code quality        | code-reviewer      | language-specific      |
| Security issue      | security-reviewer  | code-reviewer          |
| Architecture        | cloud-architect    | tech-writer            |
| Configuration/CI    | devops-engineer    | language-specific      |
| Language idioms     | python-developer, cli-developer, … | code-reviewer |

Implement the fix using the chosen approach and skill.

### 6. Review the Local Changes

Show the user the local diff for the fix (`git diff` / `git diff --staged`) and summarize what
changed and how it was verified (formatters, linters, tests). Do not commit yet.

### 7. Get User Acceptance

Ask the user to explicitly accept the changes. If they request adjustments, return to step 5
and revise. Proceed only after the user accepts.

### 8. Commit with a Conventional Commit

Once accepted, stage the fix and create a **conventional commit** (see the
**conventional-commits** instructions):

```bash
git add <changed files>
git commit -m "fix(<scope>): <summary>" -m "Resolves discussion on MR !<iid>."
```

Use `fix(...)` for BLOCKING/Major/Minor findings and `refactor(...)`/`docs(...)` for Enhancements.
Capture the resulting commit SHA (`git rev-parse --short HEAD`) for the completion note.

### 9. Post Completion Note (with Commit Reference)

Reply on the discussion thread, citing the commit SHA:

```
gitlab_merge_request_discussion_note_add(
  projectId, mergeRequestIid, discussionId,
  body: "Fixed in <commit-sha>: <one-line summary>. Verified via <tests/linters>."
)
```

### 10. Resolve the Thread

After the user confirms the fix is complete, resolve the discussion:

```
gitlab_merge_request_discussion_resolve(
  projectId, mergeRequestIid, discussionId, resolved: true
)
```

**Policy:** resolution is gated on **explicit user confirmation** per discussion. Never
resolve threads in bulk without confirmation. If the user prefers to resolve manually in the
GitLab UI, post the completion note and stop.

## Related Skills

- [gitlab-mr-review](../gitlab-mr-review/SKILL.md) — Produces the discussions this skill resolves.
- [code-reviewer](../code-reviewer/SKILL.md) — Verifies fixes and analyzes code quality.
- [test-engineer](../test-engineer/SKILL.md) — Adds coverage for test-related findings.
- [security-reviewer](../security-reviewer/SKILL.md) — Handles security findings.
