---
name: "GitLab MR Resolve"
description: "Resolve code review findings from GitLab MR discussions, prioritized by criticality: fetch, select, implement fixes, and resolve threads."
argument-hint: "Merge request URL/IID (optional; defaults to current branch)"
agent: "agent"
---
Run the **gitlab-mr-resolve** skill for the merge request given by `${input}` (an MR URL/IID),
or for the merge request associated with the current branch if none is provided.

Follow the skill end to end:

1. Fetch unresolved discussions from the MR (resolve the IID from the current branch if none
   is given).
2. Prioritize by criticality (BLOCKING → Major → Minor → Enhancement) and present a checkbox selection.
3. For the selected discussion, apply the decision gate before writing any code.
4. Implement the fix via the mapped skill (see the **implement-review-discussions** instructions).
5. Review the local changes with the user; after they accept, create a **conventional commit**.
6. Post a completion note on the thread citing the commit SHA, then — after user confirmation
   — resolve the discussion.
7. Iterate for the next discussion.

Use only Telecontext-Gitlab MCP tools for MR/discussion operations.
- Available skills: the agent skills directory
- Language guides: the **python**, **shell**, and **golang** language instructions

## Example Usage

**User Request:** "Implement the review findings from MR !3"

**Agent Workflow:**
1. Fetch discussions from MR !3
2. Parse severity levels from discussion bodies
3. Sort: 1 BLOCKING + 1 Major + 2 Minor + 1 Enhancement = 5 total
4. Present prioritized list to user
5. User selects "BLOCKING — Remove backtick from line 20"
6. Agent identifies: syntax fix (no skill needed)
7. Agent edits the file, shows the diff, and the user accepts the change
8. Agent creates a conventional commit, then posts a resolution note citing the commit SHA
9. Return to step 4; user selects next issue
10. Continue until all discussions resolved

