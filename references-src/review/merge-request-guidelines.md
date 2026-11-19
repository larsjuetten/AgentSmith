---
description: "Standard process and quality gates for conducting GitLab merge request code reviews."
applyTo: "**"
categories:
  - review-merge-requests
---
# GitLab Merge Request Review Guidelines

This document outlines the standard process and quality gates for conducting code reviews on GitLab.

## 1. Core Objectives

*   **Prevent Regressions**: Ensure changes do not break existing functionality.
*   **Maintain Architecture**: Verify that the changes align with the system's architectural patterns and design decisions.
*   **Ensure Code Quality**: Check against general clean code principles and language-specific style guides.
*   **Verify Test Coverage**: Ensure new code is accompanied by adequate tests.
*   **Security & Performance**: Actively look for security vulnerabilities and performance bottlenecks.

## 2. Review Checklist

### A. Correctness & Logic
- Does the code actually solve the problem stated in the issue/MR description?
- Do the status, acceptance and verification claims in the MR description and documentation match what the code and
  tests prove?
- Are there any edge cases or error states that have been overlooked?
- Are resources (file handles, database connections) closed correctly?

### B. Tests
- Are there new tests verifying the change?
- Do the tests cover both happy paths and edge/failure cases?
- Are the tests reliable (not flaky)?
- Is the test coverage above 80%?
- Apply the threshold to the packages and functions the change touches, and report the project-wide total
  separately. When a pipeline shows only a project-wide figure, say which figure you used.
- Verify a claim that code is untested: replace the function body in a throwaway copy with a no-op and then with an
  always-failing version, and run the tests. If nothing fails, the behavior is not asserted. If only an unrelated test
  fails, it fails incidentally.
- Check the repository's own test policy before requesting tests, for example unit tests only or no real external
  processes, and request tests that follow it.
- Missing unit tests for new or changed code, or test coverage below 80%, are a **Major** finding.

### C. Clean Code & Style
- Does the code adhere to the language-specific guidelines (PEP 8, ESLint, etc.)?
- Does the code satisfy the repository's own language instructions and their MUST / MUST NOT
  rules? Apply them by file type: the **shell** instructions for `*.sh`/`*.bash` (e.g. **no
  inline Python interpreter calls** in shell scripts), the **python** instructions for `*.py`,
  the **golang** instructions for `*.go`, and the **markdown-style-guide** for `*.md`.
- Is there any duplicate code that should be refactored?
- Are variable and function names self-describing?

### D. Security & Data Integrity
- Are inputs validated and sanitized (to prevent SQL injection, XSS, etc.)?
- Are secrets or sensitive credentials hardcoded? (MUST NOT happen)
- Is sensitive user data handled securely?

## 3. Leaving Feedback

*   **Constructive & Respectful**: Always frame feedback constructively. Focus on the code, not the person.
*   **Convention Comments**: Use conventional comments as described in https://conventionalcomments.org/.
*   **Explain "Why"**: Don't just say "change this". Explain *why* the change is beneficial.
*   **Differentiate Severity**:
    *   **Blocking**: Critical issues (correctness, security, major performance bugs) that must be fixed before merging.
    *   **Major**: Significant quality or coverage gaps to fix before merging — e.g. missing unit tests for new or changed code, or test coverage below 80%.
    *   **Minor**: Nice-to-have style adjustments or alternative implementations that shouldn't block the MR.
    *   **Low**: Observations, compatibility notes or clarifying questions that need no change to the MR.
    *   **Enhancement**: Optional improvements for a future iteration; lowest priority.
*   **Use GitLab Inline Comments**: Whenever possible, leave comments directly on the affected lines of code. If the
    line is not part of the diff, use a general discussion that names the file and line.
