---
name: "GitLab MR Review"
description: "Review a GitLab merge request diff, stage findings for selection, and post the chosen findings as inline diff comments."
argument-hint: "Merge request URL/IID (optional; defaults to current branch)"
agent: "agent"
---
Run the **gitlab-mr-review** skill for the merge request given by `${input}` (an MR URL/IID),
or for the merge request associated with the current branch if none is provided.

Follow the skill end to end:

1. Resolve the MR (from the URL/IID or the current branch).
2. Analyze the diff with the `software-engineer` skill against the **merge-request-guidelines**
   **and** the repository's language-specific instructions per file type (**shell**,
   **python**, **golang**, **markdown-style-guide**). Flag any MUST / MUST NOT violation —
   e.g. inline Python interpreter calls in shell scripts are a MUST NOT.
3. Stage all findings to `.context/REVIEW.md`.
4. Prompt the user (checkbox choices) for which findings to post.
5. Post the selected findings as inline diff discussions via Telecontext-Gitlab MCP.
6. Clean up `.context/REVIEW.md`.

Post nothing before the user selects. If no MR tools are available or the user selects
nothing, summarize the findings in chat instead.


