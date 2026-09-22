---
name: gitlab-mr-review
description: Review a GitLab merge request diff, stage findings to .context/REVIEW.md for user selection, and post selected findings as inline discussion comments on the MR diff via Telecontext-Gitlab MCP.
metadata:
  version: "1.1.0"
  domain:
    - review-operations
  categories:
    - review
  triggers: gitlab merge request review, code review posting, inline diff comments, review findings staging, discussion thread creation
  scope: review-integration
  output-format: gitlab-discussion-comments
  related-skills: software-engineer, gitlab-mr-resolve
applyTo:
  - When reviewing a GitLab merge request
  - When posting review findings as MR discussion comments
  - When staging findings for user selection before posting
skills:
  - gitlab_merge_request_list
  - gitlab_merge_request_get
  - gitlab_merge_request_discussion_create
  - gitlab_merge_request_discussion_note_add
---

# GitLab MR Review

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Review guidance](./references/review.md)

<!-- END MANAGED CATEGORY REFERENCES -->

Analyze a merge request diff, stage findings for human selection, and post the chosen
findings as **inline diff discussions** on the MR. This is the single entry point for
reviewing GitLab MRs; the `/gitlab-mr-review` prompt launches it.

## What This Skill Does

1. Resolves the target MR (from URL/IID or the current branch).
2. Delegates diff analysis to the `software-engineer` skill, applying the
   **merge-request-guidelines** quality gates.
3. Stages all findings to `.context/REVIEW.md` in a stable schema.
4. Presents the findings for user selection (checkboxes).
5. Posts each selected finding as an **inline** discussion anchored to the diff line.
6. Cleans up `.context/REVIEW.md`.

## Tooling Policy

- Use **only** Telecontext-Gitlab MCP tools for MR lookup, diff refs, and comment posting.
- Do **not** route this workflow through GitKraken or other Git provider wrappers.
- If Telecontext tools are unavailable, stop and ask the user to enable them or provide the
  MR URL/IID and project path.
- See the **telecontext-gitlab-workflow** instructions for the full MCP API reference.

## Workflow

### 1. Resolve the Merge Request

If given an MR URL/IID, use it directly (MR `!3` → `mergeRequestIid: 3`). Otherwise resolve
from the current branch:

```
gitlab_merge_request_list(
  sourceBranch: "<current-branch>",
  state: "opened",
  scope: "all",
  projectId: "<optional-project-path-or-id>"
)
```

Use the returned `project_id` and `iid` for all subsequent calls.

### 2. Analyze the Diff

Restrict analysis to files in the MR diff:

```bash
git diff <target-branch>...HEAD --name-only
```

Run the `software-engineer` skill over those files and their necessary
surrounding context.
Evaluate against the **merge-request-guidelines** checklist: correctness, tests, clean code,
security, performance. Assign each finding a severity: **BLOCKING**, **Major**, **Minor**, or
**Enhancement**. **Missing unit tests for new or changed code, or test coverage below 80%, are
a Major finding.**

Also apply the repository's **language-specific instructions** to each changed file by type,
and flag any violation of their MUST / MUST NOT rules:

- `*.sh` / `*.bash` → the **shell** instructions (e.g. **no inline Python interpreter calls**
  such as `python -c '...'` or heredoc Python blocks; `set -euo pipefail`; quoting).
- `*.py` → the **python** instructions.
- `*.go` → the **golang** instructions.
- `*.md` → the **markdown-style-guide** instructions.

These carry concrete, enforceable rules that the generic checklist does not — a MUST NOT
violation is at least a **Minor** finding (and often **Major** or **BLOCKING**), not a
stylistic nitpick.

### 3. Stage Findings to `.context/REVIEW.md`

Create `.context/` if needed and write every finding using this schema (one block each):

```markdown
### R<N> — <SEVERITY> — <path>:<line>

- **problem:** <what is wrong and why it matters>
- **suggestion:** <smallest useful fix>
- **position:** newPath=<path> newLine=<n>   # or oldPath/oldLine for removed lines
```

Number findings `R1, R2, …` so the user can select by ID. Keep `position` fields accurate —
they drive inline posting in step 5.

### 4. Present for Selection

Show the staged findings and prompt the user (checkbox choices) for which `R<N>` items to
post. Post nothing until the user confirms. If the user selects none, summarize in chat and
skip posting.

### 5. Post Selected Findings Inline

Fetch the MR diff refs once:

```
gitlab_merge_request_get(projectId, mergeRequestIid)
# -> diff_refs: { base_sha, head_sha, start_sha }
```

For each selected finding, post an inline discussion anchored to the diff line:

```
gitlab_merge_request_discussion_create(
  projectId, mergeRequestIid,
  body: "**BLOCKING** — <path> line <n>\n\n<problem>\n\nSuggested fix:\n<snippet>",
  position: {
    baseSha:  <diff_refs.base_sha>,
    headSha:  <diff_refs.head_sha>,
    startSha: <diff_refs.start_sha>,
    newPath:  "<path>",
    newLine:  <n>            # use oldPath/oldLine for removed lines; both for context lines
  }
)
```

This makes the comment appear **on the line in the diff**, not just the MR overview.

**Fallback:** if a finding has no diff line (e.g. a whole-file or structural comment) or the
line is outside the diff, post an MR-level discussion (omit `position`) whose body cites
`<path>:<line>` so it is still traceable.

### 6. Clean Up

Remove `.context/REVIEW.md` once posting is complete (or keep it if the user asks).

## Comment Format

Lead with severity for quick scanning; keep it concise and actionable:

```markdown
**BLOCKING** — src/auth/handler.ts line 58

Password validation is missing an uppercase-character check.

Suggested fix:
```typescript
const isValid =
  password.length >= 8 && /\d/.test(password) && /[A-Z]/.test(password);
```
```

### Severity Levels

- **BLOCKING** — Must fix before merge; breaks functionality, correctness, or security.
- **Major** — Significant quality or coverage gap to fix before merge; **missing unit tests
  for new or changed code, or test coverage below 80%, are Major**.
- **Minor** — Improves quality; may merge with agreement to fix in follow-up.
- **Enhancement** — Nice-to-have; consider for a future iteration.

## Common Errors

- **`404 Not Found`** — `mergeRequestIid` must be the integer IID (no `!` prefix); confirm the
  project path/ID.
- **`401 Unauthorized`** — Telecontext GitLab auth token missing or invalid.
- **Comment lands on overview, not the diff** — the `position` object (or its `newLine`) was
  missing/incorrect, or the line is not part of the diff. Recompute from `diff_refs` and the
  changed lines, or use the MR-level fallback.

## Related Skills

- [software-engineer](../software-engineer/SKILL.md) - Analyzes the diff and generates findings.
- [gitlab-mr-resolve](../gitlab-mr-resolve/SKILL.md) — Implements and resolves posted findings.
