# Telecontext-Gitlab MCP for Code Review Workflows

Use the Telecontext-Gitlab MCP server to automate code review workflows with GitLab, including creating merge requests and posting discussion comments.

## Overview

The Telecontext-Gitlab MCP provides programmatic access to GitLab operations, enabling integration of code reviews into agent workflows. This guide documents the most relevant tools for review workflows.

## Available Tools

### Merge Request Management

**`gitlab_merge_request_create`** — Create a new merge request

```
Parameters:
  - title (required): MR title
  - projectId (required): Project ID or path
  - sourceBranch (required): Source branch name
  - targetBranch (required): Target branch (usually "main")
  - description: MR description body
  - labels: Issue labels as array or comma-separated string
  - reviewerIds: Array of reviewer user IDs
  - squash: Enable squash merge (boolean)
  - removeSourceBranch: Remove source branch after merge (boolean)
```

**`gitlab_merge_request_list`** — Search and filter merge requests

```
Parameters:
  - projectId: Project ID or path
  - state: "opened", "closed", "merged", or "all"
  - search: Search term for title/description
  - labels: Comma-separated label filter
  - scope: "created_by_me", "assigned_to_me", or "all"
  - page, per_page: Pagination controls
```

### Discussion Comments (Code Review)

**`gitlab_merge_request_discussion_list`** — Fetch all discussions on an MR

```
Parameters:
  - mergeRequestIid: Merge request internal ID
  - projectId: Project ID or path
  - page, per_page: Pagination controls (optional)
```

Returns array of discussions with:
- `id` — Discussion UUID (use for follow-up notes)
- `notes[0].body` — Discussion text
- `resolvable` — Can be marked resolved
- `resolved` — Current resolution status

**`gitlab_merge_request_discussion_create`** — Post a discussion comment on an MR

```
Parameters:
  - mergeRequestIid: Merge request internal ID (from list/get operations)
  - projectId: Project ID or path
  - body: Comment text (markdown supported)
```

Returns discussion object with `id` for follow-up notes.

After creating a discussion, add follow-up notes with:

**`gitlab_merge_request_discussion_note_add`** — Add a note to an existing discussion

```
Parameters:
  - discussionId: Discussion ID (returned from discussion_create)
  - mergeRequestIid: Merge request internal ID
  - projectId: Project ID or path
  - body: Note text
```

## Example Workflow

### 1. Create Merge Request

```
POST gitlab_merge_request_create
{
  "projectId": "lars.juetten/agents",
  "sourceBranch": "feature/my-branch",
  "targetBranch": "main",
  "title": "feat: add new functionality",
  "description": "Implements X feature\n\n- Add file A\n- Add file B",
  "labels": ["feature", "review"]
}
```

Returns: `mergeRequestIid: 3`

### 2. Post Review Comments

```
POST gitlab_merge_request_discussion_create
{
  "mergeRequestIid": 3,
  "projectId": "lars.juetten/agents",
  "body": "**Blocking** — src/handler.ts line 42\n\nMissing error handling for async call."
}
```

For each review finding, create a new discussion.

### 3. (Optional) Add Follow-Up Notes

```
POST gitlab_merge_request_discussion_note_add
{
  "discussionId": "<returned from step 2>",
  "mergeRequestIid": 3,
  "projectId": "lars.juetten/agents",
  "body": "Suggested fix: Use try-catch wrapper."
}
```

## Best Practices

1. **Batch Operations** — Create the MR before posting comments (discussions require valid MR IID)
2. **Markdown Support** — Use markdown formatting for better readability:
   - `**Bold**` for emphasis
   - Code blocks with triple backticks
   - Lists for multiple points
3. **Severity Levels** — Lead comments with severity:
   - `**BLOCKING**` — Must fix before merge
   - `**Minor**` — Nice-to-have improvements
   - `**Enhancement**` — Future improvements
4. **Resolvable** — Discussions are marked resolvable, allowing authors to mark as resolved
5. **Labels** — Add appropriate labels to MR for filtering and triage:
   - `review` — Requires review
   - `documentation` — Documentation updates
   - `scaffolding` — Foundational structure
   - `blocking` — Blocks other work

## Integration with Agent Workflows

Embed Telecontext-Gitlab calls in agent prompts to:

1. **Review workflow** — Create discussion comments automatically during code review
2. **Quality gates** — Post blocking comments for policy violations
3. **Knowledge capture** — Document findings directly in MR for team visibility
4. **Automation** — Trigger related issue creation or label updates

See [prompts/review/gitlab-mr-review.prompt.md](../review/gitlab-mr-review.prompt.md) for a complete code review template that stages findings and uses this MCP to post them.

## API Reference

Complete Telecontext-Gitlab MCP tool reference: https://telecontext.telekom.net/mcp

Note: Migrate from external domain (will shut down August 31, 2026) to https://telecontext.telekom.net/mcp
