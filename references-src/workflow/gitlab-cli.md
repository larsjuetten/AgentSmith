---
description: "Shared safety and maintenance guidance for project-local GitLab lookup scripts."
categories:
  - gitlab-cli
---

# GitLab Lookup Script Maintenance

Assume the skill is installed locally in the project. When a reproducible
lookup gap or `glab` incompatibility blocks the workflow, verify it using CLI
help and sanitized evidence. Resolve this skill's installed helper path and
confirm it is inside the project, including after resolving symlinks. If it is
not, report the gap; do not modify a global installation.

Prepare a minimal candidate and a focused mocked-`glab` regression test in a
temporary location. Preserve read-only GET behavior, explicit host selection,
full pagination, filter semantics, output data and explicit errors. Run the
test and applicable checks without real credentials. Show the user the
proposed diff and test results, then ask them to accept or reject the updated
script. Use the structured question tool when available. Do not modify the
installed script or use the candidate unless the user explicitly accepts it.

On acceptance, recheck the installed script has not changed since the diff;
if it has, refresh the proposal and ask again. Update only that script, rerun
the focused test against the installed file, and report the change and
validation. On rejection or no answer, leave it unchanged and report the
blocker. Never store credentials or project-specific responses in tests.
Do not bump versions, regenerate a lock, or update other skill copies or the
skills package source; package maintainers propagate changes manually. A later
reinstallation may replace the local improvement. Approval covers only this
local script change, not other project edits, Jira or GitLab writes, commits
or pushes.
