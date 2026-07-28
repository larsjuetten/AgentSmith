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
- Are there any edge cases or error states that have been overlooked?
- Are resources (file handles, database connections) closed correctly?

### B. Tests
- Are there new tests verifying the change?
- Do the tests cover both happy paths and edge/failure cases?
- Are the tests reliable (not flaky)?
- Is the test coverage above 80%?

### C. Clean Code & Style
- Does the code adhere to the language-specific guidelines (PEP 8, ESLint, etc.)?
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
    *   **Non-Blocking/Suggestion**: Minor style adjustments or alternative implementations that are nice-to-have but shouldn't block the MR.
    *   **Nitpick**: Small stylistic preferences.
*   **Use GitLab Inline Comments**: Whenever possible, leave comments directly on the affected lines of code.
