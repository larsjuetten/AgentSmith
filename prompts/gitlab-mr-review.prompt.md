---
name: "GitLab MR Review"
description: "Review a merge request diff, report prioritized findings, and leave GitLab comments when available."
argument-hint: "Merge request URL or diff/context"
agent: "agent"
---
Review the merge request using the provided URL, diff, or selected code.

Focus on:
- Correctness and behavioral regressions
- Security and data exposure risks
- Performance or scalability issues
- Missing or weak tests
- Maintainability problems that could cause future bugs

Review requirements:
- Use code-reviewer skill to analyze the diff and context.
- Start with the most important findings first.
- Be concrete and cite file paths and line numbers when possible.
- Explain why each finding matters and suggest the smallest useful fix.
- If there are no substantive issues, say so explicitly and mention any residual risks.
- Keep the response concise and review-oriented.
- If GitLab comment tools are available in the session, leave concise inline comments on the relevant lines and then summarize what was commented. Use the telecontext mcp server's GitLab tools to do so.
- Before actually posting comments, ask the user to confirm that they want to post them. Only post comments after receiving confirmation. Ask the user with checkboxes which comments are supposed to be posted.If the user does not confirm, provide a summary of the findings instead.

Prefer actionable feedback over general commentary.

Files to analyse:

- Only files that are part of the merge request diff. You can get the list of files in the diff using the following command:
  ```bash
  git diff main...HEAD --name-only
  ```
- If needed also take into account the context of the surrounding code in the repository, but do not review unrelated files.


