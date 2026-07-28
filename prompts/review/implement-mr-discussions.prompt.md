---
name: "Implement MR Review Discussions"
description: "Resolve code review findings from GitLab MR discussions, prioritized by criticality. Fetches discussions, sorts by severity, prompts for selection, and implements fixes."
argument-hint: "Merge request URL, IID, or MR number"
agent: "agent"
---

Implement and resolve code review findings from GitLab merge request discussions.

## Instructions

1. **Fetch Discussions** — Use Telecontext-Gitlab MCP to list all discussions on the MR:
   ```
   gitlab_merge_request_discussion_list(
     mergeRequestIid: <number>,
     projectId: <string or number>
   )
   ```

2. **Parse & Prioritize** — Extract criticality from discussion body prefixes:
   - `**BLOCKING**` → Priority 1 (must fix before merge)
   - `**Minor**` → Priority 2 (improves quality)
   - `**Enhancement**` → Priority 3 (nice-to-have)

   Sort by priority, then by file path, then by line number.

3. **Present Selection** — Show ordered list of discussions with checkboxes:
   - Display criticality level, file path, line number, and issue description
   - Highlight BLOCKING issues as urgent
   - Allow user to select which discussion to resolve first
   - Optional: Filter by `criticality:blocking`, `criticality:minor`, `file:*`, etc.

4. **Analyze Selected Discussion** — Extract from discussion body:
   - File path and line number
   - Problem statement
   - Suggested fix (if provided)
   - Related skill requirements

5. **Determine Required Skill** — Map issue type to implementation skill:
   - Syntax/parsing errors → code-reviewer
   - Missing tests → test-master
   - Documentation gaps → tech-explainer
   - Code quality → code-reviewer
   - Security issues → security-reviewer
   - Architecture → cloud-architect
   - Configuration → devops-engineer
   - Language best practices → python-pro, cli-developer, etc.

   Reference [instructions/review/implement-review-discussions.md](../instructions/review/implement-review-discussions.md) for mapping.

6. **Implement Fix** — Using identified skill(s):
   - Read affected file(s)
   - Apply suggested fix or implement improvement
   - Run formatters, linters, tests as appropriate
   - Verify correctness

7. **Commit Changes** — Use conventional commits:
   - For BLOCKING/Minor: `fix(scope): brief description`
   - For Enhancement: `refactor(scope)` or `docs(scope):`
   - Reference the issue in commit body if applicable

8. **Mark Discussion Resolved** — Post follow-up note with:
   ```
   gitlab_merge_request_discussion_note_add(
     discussionId: "<from step 1>",
     mergeRequestIid: <number>,
     projectId: <string or number>,
     body: "✅ **Resolved**\n\nFix committed as: <commit_sha>\n\nChanges:\n- ...\n\nReady for review."
   )
   ```

9. **Iterate** — Return to step 3 and select next discussion to resolve.

## Search Filters

Support filtering discussions by criticality:

- `criticality:blocking` — Show only BLOCKING discussions
- `criticality:minor` — Show only Minor issues
- `criticality:enhancement` — Show only Enhancement issues
- `file:<pattern>` — Filter by file path
- `line:<number>` — Filter by line number
- `resolved:true|false` — Filter by resolution status

Combine multiple filters: `criticality:blocking,minor file:src/`

## Workflow Notes

- **Start with BLOCKING** — Required for MR approval
- **Batch by file** — Implement multiple Minor fixes in same file together
- **Verify thoroughly** — Run tests/linters before marking resolved
- **Document rationale** — Include in resolution note for traceability
- **Use appropriate skills** — Don't skip skill determination; ensures best practices
- **Commit frequently** — One fix per commit for clarity

## Related Resources

- Implementation guide: [instructions/review/implement-review-discussions.md](../instructions/review/implement-review-discussions.md)
- Review workflow: [prompts/review/gitlab-mr-review.prompt.md](../review/gitlab-mr-review.prompt.md)
- Posting reviews: [instructions/review/telecontext-gitlab-workflow.md](../instructions/review/telecontext-gitlab-workflow.md)
- Available skills: [skills/](../../skills/)
- Language guides: [instructions/languages/](../languages/)

## Example Usage

**User Request:** "Implement the review findings from MR !3"

**Agent Workflow:**
1. Fetch discussions from MR !3
2. Parse severity levels from discussion bodies
3. Sort: 1 BLOCKING + 3 Minor + 1 Enhancement = 5 total
4. Present prioritized list to user
5. User selects "BLOCKING — Remove backtick from line 20"
6. Agent identifies: syntax fix (no skill needed)
7. Agent edits file, commits, posts resolution note
8. Return to step 4; user selects next issue
9. Continue until all discussions resolved

