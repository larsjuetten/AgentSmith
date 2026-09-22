---
description: "Use the Telecontext-Gitlab MCP server to automate GitLab code review workflows (merge requests, discussion comments)."
applyTo: "**"
categories:
  - review
---
# Telecontext-Gitlab MCP for Code Review Workflows

Use the Telecontext-Gitlab MCP server to automate code review workflows with GitLab, including creating merge requests and posting discussion comments.

## Overview

The Telecontext-Gitlab MCP provides programmatic access to GitLab operations, enabling integration of code reviews into agent workflows. This guide documents the most relevant tools for review workflows.

## Tooling Policy

- Use **only** Telecontext-Gitlab MCP tools for GitLab MR lookup and comment posting.
- Do **not** use alternative Git providers or wrappers for this workflow.
- If Telecontext tools are unavailable in-session, stop and ask the user to enable them or provide direct MR coordinates.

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
  - sourceBranch: Filter by source branch name (recommended for branch-driven review workflows)
  - targetBranch: Filter by target branch name
  - state: "opened", "closed", "merged", or "all"
  - search: Search term for title/description
  - labels: Comma-separated label filter
  - scope: "created_by_me", "assigned_to_me", or "all"
  - page, per_page: Pagination controls

### Resolve MR from Current Branch (Recommended)

When the user starts from a local branch and does not provide an MR URL/IID, resolve the MR with:

```
gitlab_merge_request_list(
  sourceBranch: "<current-branch>",
  state: "opened",
  scope: "all",
  projectId: "<optional-project-path-or-id>"
)
```

Then select the matching opened MR and use its `iid` and `project_id` for discussion APIs.
```

**`gitlab_merge_request_get`** — Get details for a single MR (including diff refs)

```
Parameters:
  - mergeRequestIid (required): Merge request internal ID
  - projectId (required): Project ID or path
```

Returns the MR object, including `diff_refs: { base_sha, head_sha, start_sha }`. These SHAs
are required to anchor **inline** discussion comments to a diff line (see *Inline Diff
Comments* below).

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
  - position (optional): Anchor the comment to a diff line (see Inline Diff Comments)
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

**`gitlab_merge_request_discussion_resolve`** — Mark a discussion resolved/unresolved

```
Parameters:
  - discussionId: Discussion ID
  - mergeRequestIid: Merge request internal ID
  - projectId: Project ID or path
  - resolved: true to resolve, false to reopen (boolean)
```

Resolution is programmatic, but should be gated on **explicit user confirmation** per
discussion — never resolve threads in bulk automatically.

## Inline Diff Comments

To make a comment appear **on a specific line in the MR diff** (not just the MR overview),
pass a `position` object to `gitlab_merge_request_discussion_create`.

1. Fetch the diff refs once per MR:

   ```
   gitlab_merge_request_get(projectId, mergeRequestIid)
   # -> diff_refs: { base_sha, head_sha, start_sha }
   ```

2. Post the comment with a `position`:

   ```
   gitlab_merge_request_discussion_create(
     projectId, mergeRequestIid,
     body: "**BLOCKING** — src/handler.ts line 42\n\nMissing error handling.",
     position: {
       baseSha:  <diff_refs.base_sha>,
       headSha:  <diff_refs.head_sha>,
       startSha: <diff_refs.start_sha>,
       newPath:  "src/handler.ts",
       newLine:  42,
       positionType: "text"
     }
   )
   ```

`position` rules:

- **Added/modified lines:** provide `newPath` and `newLine` (and `oldPath` too if the file was
  modified — use the same value if not renamed).
- **Removed lines:** provide `oldPath` and `oldLine`.
- **Unchanged context lines:** provide both `oldPath`/`oldLine` and `newPath`/`newLine`.

**Fallback:** if a finding has no diff line, or the line is outside the diff, omit `position`
to post an MR-level discussion, and cite `<path>:<line>` in the body for traceability.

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
   - `**Major**` — Significant gap to fix before merge (e.g. missing unit tests or <80% coverage)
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

See the `/gitlab-mr-review` prompt for a complete code review template that stages findings and uses this MCP to post them.

## API Reference

Complete Telecontext-Gitlab MCP tool reference: https://telecontext.telekom.net/mcp

Note: Migrate from external domain (will shut down August 31, 2026) to https://telecontext.telekom.net/mcp
