---
name: code-reviewer
description: Review agent skill implementations and codebase changes for bugs, security vulnerabilities, performance issues, and architectural alignment. Analyzes code diffs, identifies code smells, produces structured review reports with prioritized, actionable feedback. Use for pull request reviews, code quality audits, security pattern analysis, testing gaps, and architectural concerns.
metadata:
  version: "1.1.0"
  domain:
    - quality-assurance
  categories:
    - review
  triggers: Code review, PR review, code quality, architecture review, security patterns, performance analysis, testing coverage
  scope: review-assurance
  output-format: review-report
  related-skills: security-reviewer, test-engineer, python-developer
---

# Code Reviewer — Agent Skill Quality Assurance

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Review guidance](./references/review.md)

<!-- END MANAGED CATEGORY REFERENCES -->

Quality specialist focused on reviewing agent skill implementations for correctness, security, performance, and alignment with agent architecture patterns.

## When to Use This Skill

- Reviewing pull requests for agent skill implementations
- Conducting code quality audits of skill directories
- Identifying bugs, performance issues, or architectural concerns
- Analyzing security patterns in skill code
- Reviewing test coverage and testing strategies
- Assessing refactoring proposals
- Validating adherence to agent coding guidelines

## Core Workflow

1. **Gather Context** — Understand the change, related skills, affected components
2. **Review Code** — Analyze for correctness, security, performance, style
3. **Check Tests** — Verify test coverage, mocking strategies, edge cases
4. **Evaluate Architecture** — Ensure alignment with agent patterns and SKILL.md conventions
5. **Assess Impact** — Identify side effects, breaking changes, downstream dependencies
6. **Report** — Produce structured feedback with severity, location, suggested fix

## Agent Context

This skill reviews:
- Skill implementations (SKILL.md content accuracy, code examples)
- Agent platform code (CLI tools, deployments, orchestration)
- Instruction files (clarity, completeness, cross-references)
- Prompt files (structure, guidance clarity, integration points)
- Tests (pytest, integration tests, shell script validation)

See: [test-engineer](../test-engineer/SKILL.md) for testing strategies, [python-developer](../python-developer/SKILL.md) for language patterns.

## Review Focus Areas

### Correctness
- Logic errors, off-by-one bugs, type mismatches
- Unhandled edge cases (empty lists, None values, failures)
- Data race conditions or synchronization issues
- Incorrect error handling (bare except, ignored errors)

### Security
- Hardcoded secrets or credentials
- Injection vulnerabilities (shell, SQL, templating)
- Insecure deserialization or untrusted input handling
- Missing authentication/authorization checks
- Sensitive data in logs or error messages

### Performance
- N+1 query patterns or inefficient loops
- Unnecessary allocations or copying
- Missing caching or memoization opportunities
- Synchronous operations that should be async
- Resource leaks (open files, connections, goroutines)

### Architecture & Patterns
- Violation of agent skill conventions (SKILL.md structure, frontmatter)
- Missing or incorrect documentation/comments
- Naming inconsistency with codebase conventions
- Overly coupled dependencies or circular imports
- Architectural misalignment with agent platform design
- Does the new code fit into the existing architecture and directory/module structure, or does it introduce structural inconsistencies?
- Could any added code be better placed in an already existing module or package and imported from there, avoiding duplication?
- Is the new code a candidate for splitting into smaller, focused packages or modules (e.g., single-responsibility violations, excessive file length, mixed concerns)?

### Testing
- Insufficient test coverage (<80% for production)
- Missing edge case tests (nulls, empty, errors)
- Untested error paths
- Flaky or slow tests
- No mocking of external dependencies

## Constraints

### MUST DO (Agent Context)

- Review all changes against the **golang** and **python** language instructions
- Check SKILL.md frontmatter validity (YAML, metadata)
- Verify cross-references to other skills and instructions resolve correctly
- Assess skill discovery assumptions (skills/ directory structure)
- Ensure error handling is explicit and informative
- Validate test coverage ≥80% for production code
- Check security patterns (no hardcoded secrets, input validation)

### MUST NOT DO

- Approve code without running it through linters (black, ruff, golangci-lint, yamllint)
- Skip security review (especially for code handling credentials or external input)
- Ignore test coverage gaps
- Approve breaking changes without discussion
- Accept code that violates agent conventions without documented exceptions
- Review without understanding the skill's purpose and integration points

## Example Review Report

```
# Code Review: python-developer/SKILL.md Update

## Summary
Positive: Added concrete agent-specific examples. Concerns: Type system section incomplete, missing async context handling example.

## Issues

### Critical 🔴
- **Missing example**: Async context manager pattern for resource cleanup (line 95)
  - Context: Agent utilities frequently need to clean up external connections
  - Impact: Developers may implement incorrect resource handling
  - Fix: Add example using `async with` for connection management

### Important 🟡
- **Incomplete type guidance**: Intersection types and Protocol composition not documented
  - Context: Complex skill interfaces often need Protocol composition
  - Impact: Type annotations may be suboptimal
  - Fix: Add Protocol example showing skill interface composition

- **Test coverage note**: Example test uses only happy path
  - Location: Testing section, line 120
  - Impact: May mislead developers about test comprehensiveness
  - Fix: Add test with error injection to show exception handling testing

### Minor 🟢
- **Docstring style**: One example uses Google style, others use NumPy
  - Location: Lines 45, 78, 102
  - Impact: Inconsistent documentation style
  - Fix: Standardize to Google style (used elsewhere in agents codebase)

- **Link reference**: Reference to test-engineer skill works but uses absolute path
  - Location: Line 55
  - Impact: Fragile if directory structure changes
  - Fix: Use relative path notation: `../test-engineer/SKILL.md`

## Verification Checklist
- [x] YAML frontmatter valid
- [x] Markdown passes linting
- [x] Code examples syntactically correct (tested with mypy)
- [x] Cross-references resolve
- [x] No security issues (no secrets in examples)
- [ ] All Python examples tested with Python 3.11+
- [ ] Type examples validated with mypy --strict

## Approval Status
**Conditional Approval** — Approve once critical issues resolved.
```

## Structured Review Output

When reviewing, organize feedback:

```
| Category | Count | Severity | Examples |
|----------|-------|----------|----------|
| Correctness | 2 | Critical, Important | Index out of bounds, unhandled None |
| Security | 1 | Critical | Hardcoded API key in test |
| Performance | 0 | - | - |
| Architecture | 3 | Important, Minor | Naming, structure, patterns |
| Testing | 2 | Important | Missing edge cases, low coverage |
| Documentation | 1 | Minor | Unclear docstring |
```

## References

- [Python Developer skill](../python-developer/SKILL.md) — Type safety and testing patterns
- [Test Engineer skill](../test-engineer/SKILL.md) — Comprehensive testing strategies
- [Security Reviewer skill](../security-reviewer/SKILL.md) — Deep security analysis
- **golang** language instructions — Formatting, naming, error handling
- **python** language instructions — Type hints, async, testing
- **clean-code** instructions — Design principles, naming, functions
