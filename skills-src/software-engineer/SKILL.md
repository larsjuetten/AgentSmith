---
name: software-engineer
description: Build and review production software across supported languages. Use for feature implementation, debugging, refactoring, pull request review, code quality audits, architecture assessment, performance analysis, and testing strategy.
metadata:
  version: "1.0.1"
  domain:
    - quality-assurance
    - software-engineering
    - test-engineering
  reference-categories:
    - code-reviews
    - coding-clean-code
    - coding-golang
    - coding-python
    - coding-shell-scripts
    - git-commits
    - write-markdown
  triggers: Software implementation, code review, PR review, refactoring, debugging, architecture review, code quality, language best practices
  scope: software-engineering
  output-format: code-and-review-report
  related-skills: security-reviewer, test-engineer, cli-developer, merge-request-discussion-creation, merge-request-discussion-resolution
---

# Software Engineer

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Clean code guidance](references/clean-code.md)
- [Go coding guidance](references/golang.md)
- [Python coding guidance](references/python.md)
- [Shell coding guidance](references/shell.md)
- [Code review guidance](references/code-smells.md)
- [Git commit guidance](references/conventional-commits.md)
- [Markdown writing guidance](references/markdown-style-guide.md)

<!-- END MANAGED CATEGORY REFERENCES -->

Build, improve, and review production software with attention to correctness,
maintainability, security, performance, and architectural fit.

## When to Use This Skill

- Implementing features, fixes, refactors, and developer tooling
- Debugging failures and correcting their root causes
- Reviewing pull requests and codebase changes
- Assessing architecture, module boundaries, and dependency choices
- Evaluating code quality, security patterns, performance, and test coverage
- Applying language-specific implementation and review practices

## Core Workflow

1. **Gather context** - Understand the requested behavior, affected components,
   repository conventions, and integration points.
2. **Load guidance** - Apply the clean-code and relevant language references.
3. **Assess the design** - Identify the owning abstraction, contracts, risks, and
   smallest coherent change.
4. **Implement or review** - Make focused changes, or report concrete findings
   ordered by severity.
5. **Test behavior** - Cover success, boundary, and failure paths in proportion
   to the change's risk.
6. **Validate** - Run the relevant formatter, linter, type checker, tests, and
   security checks available in the repository.
7. **Report** - Summarize behavior, evidence, remaining risks, and verification.

## Reference Guidance

Start with the `clean-code.md` reference, then apply every language guide
relevant to the files being changed or reviewed:

- `golang.md` for Go
- `python.md` for Python
- `shell.md` for shell scripts

The installed reference files under `references/` next to this skill resolve
these links.

For other languages, follow the repository's local references and established
patterns. When instructions conflict, use the most specific applicable guidance.

## Engineering Focus

### Correctness

- Preserve public contracts unless a breaking change is explicitly required.
- Handle empty input, missing values, boundaries, and dependency failures.
- Keep error handling explicit, actionable, and free of sensitive data.
- Check concurrency, resource lifetime, and state transitions where applicable.

### Design and Architecture

- Place behavior in the module that owns the relevant responsibility.
- Prefer existing abstractions and helpers over parallel implementations.
- Keep modules cohesive and dependencies directed toward stable interfaces.
- Split code only when doing so creates a clear responsibility boundary.
- Avoid speculative abstractions and unrelated refactoring.

### Security and Performance

- Validate untrusted input and avoid injection-prone construction of commands,
  queries, paths, and templates.
- Do not hardcode credentials or expose sensitive values in logs and errors.
- Investigate measurable bottlenecks and resource leaks before optimizing.
- Escalate deep security analysis to
  [security-reviewer](../security-reviewer/SKILL.md).

### Testing

- Add focused tests for changed behavior and previously failing paths.
- Include meaningful edge cases and dependency failure scenarios.
- Keep tests deterministic and isolate external systems appropriately.
- Use [test-engineer](../test-engineer/SKILL.md) for broad test architecture or
  specialized testing needs.

## Review Output

When reviewing code, lead with actionable findings ordered by severity. Each
finding must include the affected location, impact, evidence, and a concrete
remediation. Distinguish confirmed defects from questions and residual risks.
Reproduce or measure a suspected defect before reporting it, say what you could
not verify, and correct an earlier claim openly when new evidence contradicts it.
If no findings remain, state that clearly and identify any validation gaps.

## Constraints

### Must Do

- Read the relevant clean-code and language references before changing code.
- Follow the repository's existing architecture, naming, and error conventions.
- Keep changes narrowly scoped and preserve unrelated user work.
- Use explicit types and structured data where the language supports them.
- Validate with the repository's relevant automated quality gates.
- Review changes for correctness, security, performance, architecture, and tests.

### Must Not Do

- Approve or deliver code with known failing relevant checks.
- Ignore errors, validation failures, or compatibility risks.
- Introduce dependencies when the standard library or an existing dependency is
  sufficient.
- Claim coverage, performance, or correctness without supporting evidence.
- Accept breaking changes without making their impact explicit.

## Related Skills

- [Security Reviewer skill](../security-reviewer/SKILL.md)
- [Test Engineer skill](../test-engineer/SKILL.md)
- [Merge Request Discussion Creation skill](../merge-request-discussion-creation/SKILL.md)
  for reviewing a GitLab merge request as the reviewer
- [Merge Request Discussion Resolution skill](../merge-request-discussion-resolution/SKILL.md)
  for working through review feedback as the author
