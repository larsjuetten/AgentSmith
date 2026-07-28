---
name: Telecontext-Gitlab MCP for Code Review
description: Post code review findings to GitLab merge requests using Telecontext-Gitlab MCP
applyTo:
  - When posting MR discussion comments
  - When automating code review workflows
  - When integrating GitLab with agent workflows
skills:
  - gitlab_merge_request_create
  - gitlab_merge_request_discussion_create
  - gitlab_merge_request_discussion_note_add
---

# Telecontext-Gitlab MCP for Code Review Workflows

## What This Skill Does

Automates posting of code review findings to GitLab merge requests using the Telecontext-Gitlab MCP server. This enables agent-driven review workflows where findings are automatically captured and communicated via GitLab discussions.

## When to Use

- After completing a code review and wanting to post findings to GitLab
- Automating quality gates that require MR comments
- Creating discussion threads for collaborative review
- Integrating review workflows into agent-assisted development practices

## How It Works

### 1. Gather Review Findings

Complete your code review and document findings with:
- File path and line number
- Severity level (BLOCKING, Minor, Enhancement)
- Problem statement
- Suggested fix

### 2. Create or Find the Merge Request

Get the merge request IID (internal ID) via:
```
gitlab_merge_request_list(projectId, state="opened", search="...")
```

Or directly via URL (MR !3 → IID is 3).

### 3. Post Discussion Comments

For each finding, call:

```
gitlab_merge_request_discussion_create(
  mergeRequestIid: 3,
  projectId: "lars.juetten/agents",
  body: "**BLOCKING** — file.ts line 42\n\nProblem statement.\n\nSuggested fix: ..."
)
```

**Important:**
- Returns `discussionId` for follow-up notes
- Discussions are resolvable (author can mark resolved)
- Markdown formatting supported (bold, code blocks, lists)

### 4. (Optional) Add Follow-Up Notes

Continue a discussion with:

```
gitlab_merge_request_discussion_note_add(
  discussionId: "<from step 3>",
  mergeRequestIid: 3,
  projectId: "lars.juetten/agents",
  body: "Additional context or clarification..."
)
```

## Best Practices

### Comment Format

Lead with severity for quick scanning:

```markdown
**BLOCKING** — src/handler.ts line 42

Missing error handling for async operation.

Current code:
```typescript
const result = await fetchData();
```

Should be:
```typescript
try {
  const result = await fetchData();
} catch (error) {
  logger.error("Fetch failed", error);
  throw new AppError("Data unavailable");
}
```
```

### Severity Levels

- **BLOCKING** — Must fix before merge; breaks functionality or violates policy
- **Minor** — Improves code quality; can be merged with agreement to fix post-merge
- **Enhancement** — Nice-to-have; consider for future iterations

### Labeling

Tag the MR with appropriate labels during creation:
- `review` — Requires review
- `documentation` — Doc-only changes
- `scaffolding` — Foundational structure
- `feature`, `bugfix` — Change type
- `blocking` — Blocks other work

### Workflow Integration

Use with [prompts/review/gitlab-mr-review.prompt.md](../../prompts/review/gitlab-mr-review.prompt.md):

1. **Analyze** — Run review prompt on diff
2. **Stage** — Write findings to `.context/REVIEW.md`
3. **Select** — User checks which findings to post
4. **Post** — Call `gitlab_merge_request_discussion_create` for each selection
5. **Cleanup** — Remove temporary `.context/REVIEW.md`

This ensures findings are reviewed before posting and users maintain full control.

## Required Context

- **MR IID**: Internal ID of target merge request (number)
- **Project ID**: Can be project path (e.g., `"lars.juetten/agents"`) or numeric ID
- **GitLab Access**: Telecontext-Gitlab MCP must be authenticated with GitLab instance

## Common Errors

**Error:** `401 Unauthorized`
- Check GitLab auth token in Telecontext config
- Verify project path is correct

**Error:** `404 Not Found`
- Verify `mergeRequestIid` (must be integer, not the "!" prefix)
- Confirm project ID/path is correct

**Error:** Discussion appears on MR overview, not inline
- Line-specific comments require diff refs; discussions are always at MR level
- This is expected behavior—discussions thread conversation regardless of file

## API Reference

Full details: [instructions/review/telecontext-gitlab-workflow.md](../../instructions/review/telecontext-gitlab-workflow.md)

Tool reference: https://telecontext.telekom.net/mcp (migrate from external domain by August 31, 2026)

## Example: Real-World Review

```python
# 1. Create MR
mr = gitlab_merge_request_create(
  projectId="lars.juetten/agents",
  sourceBranch="feature/auth",
  targetBranch="main",
  title="feat: add JWT authentication",
  labels=["feature", "security", "review"]
)
# Returns: mergeRequestIid = 42

# 2. Post BLOCKING findings
gitlab_merge_request_discussion_create(
  mergeRequestIid=42,
  projectId="lars.juetten/agents",
  body="""**BLOCKING** — src/auth/handler.ts line 58

Password validation is missing uppercase character check.

Current:
```typescript
const isValid = password.length >= 8 && /\d/.test(password);
```

Should be:
```typescript
const isValid = (
  password.length >= 8 &&
  /\d/.test(password) &&
  /[A-Z]/.test(password)
);
```
"""
)

# 3. Post minor findings
gitlab_merge_request_discussion_create(
  mergeRequestIid=42,
  projectId="lars.juetten/agents",
  body="""**Minor** — src/auth/handler.ts line 120

Log message could include user ID for audit trail.

Current:
```typescript
logger.info("Login attempt");
```

Should be:
```typescript
logger.info("Login attempt", { userId: user.id });
```
"""
)
```

## Related Skills

- [code-reviewer](../code-reviewer/SKILL.md) — Analyze code and generate findings
- [caveman-review](../caveman-review/SKILL.md) — Compress review comments for brevity
- Agent prompt: [gitlab-mr-review.prompt.md](../../prompts/review/gitlab-mr-review.prompt.md)
