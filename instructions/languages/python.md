---
description: "Python 3.10+ engineering guidance for type-safe, maintainable production code and tests."
applyTo: "**/*.py"
categories:
  - development
  - review
---
# Python Engineering Guide

We target Python 3.10+ and adhere to high standards of type safety, explicit
error handling, maintainability, and test quality.

## 1. Style & Formatting

- **PEP 8**: Strictly follow PEP 8 style guidelines.
- **Formatting Tools**: Use `black` or `ruff format` to auto-format code.
- **Linting**: Use `ruff` for fast and comprehensive linting.

## 2. Type Hints

- **Strict Typing**: Add explicit type hints to function arguments, return
  types, and public variables.
- **Modern Syntax**: Use modern type hinting syntax (Python 3.10+):
  - Use `|` instead of `Union` and `Optional`, such as `value: str | None`.
  - Use built-in collections, such as `list[str]` instead of `List[str]`.
- **Structured Data**: Use dataclasses or typed dictionaries for structured
  data instead of untyped dictionaries.
- **Interfaces**: Use `Protocol` for structural interfaces when callers need
  substitutable implementations.
- **Validation**: Validate types statically using `mypy` in strict mode.

## 3. Code Conventions

- **Docstrings**: Give all public modules, classes, functions, and methods
  Google-style or Sphinx-style docstrings.
- **File Operations**: Use `pathlib.Path` instead of `os.path`.
- **Defaults**: Never use mutable default arguments.
- **Exceptions**: Catch specific exceptions, add actionable context, and never
  use a bare `except` clause or silently ignore failures.
- **Async/Await**: Use async programming patterns for I/O-bound work and keep
  sync/async boundaries explicit.
- **F-Strings**: Prefer f-strings over `%` formatting or `.format()`.

## 4. Testing

- **Framework**: Use `pytest` for all unit and integration tests.
- **Fixtures**: Use pytest fixtures for setup, teardown, and dependency
  injection.
- **Cases**: Test success paths, boundaries, invalid input, and dependency
  failures. Mock external dependencies at clear boundaries.
- **Coverage**: Target at least 90% test coverage for new production code.

## 5. Dependencies and Configuration

- **Configuration**: Accept paths and configuration as parameters or read them
  from the environment. Do not hardcode environment-specific values.
- **Dependencies**: Prefer the standard library or existing project
  dependencies. Add packages only when they remove meaningful complexity.
- **Resource Management**: Use context managers for files, connections, and
  other resources that require deterministic cleanup.

## 6. Interop With Shell Scripts

- **Avoid Inline Interpreter Calls in Bash**: Do not rely on inline Python
  execution in shell scripts, such as `python -c '...'`, `python3 -c '...'`, or
  heredoc Python blocks. Keep Python logic in versioned `.py` files and invoke
  those files from Bash.
