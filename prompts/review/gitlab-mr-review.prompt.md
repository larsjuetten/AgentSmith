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
- Maintainability problems that could cause future bugs (see [clean code guidelines](../../instructions/general/clean-code.md))

Review requirements:
- Use code-reviewer skill to analyze the diff and context.
- Start with the most important findings first.
- Be concrete and cite file paths and line numbers when possible.
- Explain why each finding matters and suggest the smallest useful fix.
- If there are no substantive issues, say so explicitly and mention any residual risks.
- Keep the response concise and review-oriented.
- If GitLab comment tools are available in the session:
  1. Write your full, detailed review findings first into a temporary document at `.context/REVIEW.md` (creating the directory `.context` if it doesn't exist). Format the findings clearly as a numbered list of issues, citing file paths and line numbers.
  2. Present the contents of `.context/REVIEW.md` to the user and prompt them (using checkbox choices) to select which of the found issues they want to post to GitLab.
  3. For each selected issue, use the Telecontext-Gitlab MCP server's `gitlab_merge_request_discussion_create` tool to post a concise discussion comment on the merge request. See [telecontext-gitlab-workflow.md](../../instructions/review/telecontext-gitlab-workflow.md) for complete API reference and examples, and [telecontext-gitlab-review skill](../../skills/telecontext-gitlab-review/SKILL.md) for discussion format guidelines.
  4. Once done, clean up the `.context/REVIEW.md` file (or keep it if requested by the user).
- If GitLab comment tools are not available, or if the user does not select any issues, provide a summary of your findings directly in the chat instead.

Prefer actionable feedback over general commentary.

Files to analyse:

- Only files that are part of the merge request diff. You can get the list of files in the diff using the following command:
  ```bash
  git diff main...HEAD --name-only
  ```
- If needed also take into account the context of the surrounding code in the repository, but do not review unrelated files.


