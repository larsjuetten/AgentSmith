---
description: "Python coding style targeting 3.10+ with strict type safety and code quality standards."
applyTo: "**/*.py"
categories:
  - development
  - review
---
# Python Coding Style Guide

We target Python 3.10+ and adhere to high standards of type safety and code quality.

## 1. Style & Formatting

*   **PEP 8**: Strictly follow PEP 8 style guidelines.
*   **Formatting Tools**: Use `black` or `ruff format` to auto-format code.
*   **Linting**: Use `ruff` for fast and comprehensive linting.

## 2. Type Hints

*   **Strict Typing**: Always use explicit type hints for function arguments, return types, and public variables.
*   **Modern Syntax**: Use modern type hinting syntax (Python 3.10+):
    *   Use `|` instead of `Union` and `Optional` (e.g., `value: str | None`).
    *   Use built-in collections directly (e.g., `list[str]` instead of `List[str]`).
*   **Validation**: Validate types statically using `mypy` in strict mode.

## 3. Code Conventions

*   **Docstrings**: All public modules, classes, functions, and methods must have docstrings. Use Google-style or Sphinx-style docstrings.
*   **Async/Await**: Use async programming patterns where appropriate (e.g., I/O bound tasks) and utilize `asyncio` correctly.
*   **F-Strings**: Always prefer f-strings for string formatting over `%` formatting or `.format()`.

## 4. Testing

*   **Framework**: Use `pytest` for all unit and integration tests.
*   **Fixtures**: Use pytest fixtures for setup/teardown and dependency injection.
*   **Coverage**: Target at least 80% test coverage for new code.

## 5. Interop With Shell Scripts

*   **Avoid Inline Interpreter Calls in Bash**: Do not rely on inline Python execution
    in shell scripts (for example, `python -c '...'`, `python3 -c '...'`, or heredoc
    Python blocks). Keep Python logic in versioned `.py` files and invoke those files
    from Bash.
