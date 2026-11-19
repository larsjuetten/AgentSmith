---
description: "General clean-code principles for writing readable, maintainable code across all languages."
applyTo: "**"
categories:
  - code-reviews
  - coding-clean-code
---
# General Clean Code Guidelines

These guidelines are based on industry best practices for writing clean, maintainable, and readable code.

## 1. Design Principles

*   **Single Responsibility Principle (SRP)**: A class, module, or function should have one, and only one, reason to change.
*   **Don't Repeat Yourself (DRY)**: Avoid duplication. Abstract common logic into reusable functions, classes, or modules.
*   **Keep It Simple, Stupid (KISS)**: Simple code is easier to maintain, debug, and extend. Avoid over-engineering.
*   **You Aren't Gonna Need It (YAGNI)**: Do not add functionality until it is actually needed. Focus on current requirements.
*   **Integration Operation Segregation Principle (IOSP)**: A function either integrates other functions, wiring them
    together without logic of its own, or operates, containing the logic and calling no application functions. It
    never does both.
*   **Command-Query Separation**: Separate queries from commands (mutations). Keep side effects isolated from query
    logic.
*   **Same Level of Abstraction**: Keep code within a function or module at consistent abstraction levels. Don't mix high-level logic with low-level implementation details.
*   **Inversion of Control**: Depend on abstractions, not concrete implementations. Inject dependencies rather than hardcoding them.
*   **Composition over Inheritance**: Prefer polymorphic composition and delegation over deep class inheritance hierarchies.

## 2. Naming Conventions

*   **Intention-Revealing**: Names should reveal intent. A variable named `elapsedTimeInDays` is better than `d`.
*   **Pronounceable & Searchable**: Use names that can be easily discussed and found in the codebase.
*   **Consistency**: Use the same name for the same concept across the codebase (e.g., don't mix `fetch`, `retrieve`, and `get` for the same action).

## 3. Functions & Methods

*   **Small**: Functions should be small. Ideally, they should fit on a single screen and do only one thing.
*   **Single Level of Abstraction**: The statements within a function should all be at the same level of abstraction.
*   **Few Arguments**: Limit the number of function arguments. Use object parameter patterns if more than 3 arguments are needed.
*   **No Side Effects**: Functions should do what their name implies and nothing else. Avoid unexpected modifications to state.

## 4. Error Handling

*   **Use Exceptions/Explicit Errors**: Do not return error codes. Use language-native exception handling or explicit error return types (e.g., Rust's `Result` or Go's `error`).
*   **Write Try-Catch-Finally First**: Define the boundaries of your transactions and operations clearly.
*   **Don't Return or Pass Null/None**: Avoid returning null/none values that require constant null-checking. Use null-safe patterns or default objects.
*   **Fail Fast**: Validate required inputs and configuration once, up front and before any side effect. Report every
    missing or invalid part together, not one at a time part-way through the work.

## See Also

These general principles should be applied across all languages. For language-specific implementations, see:

- the **python** language instructions — Type hints, async patterns, testing with pytest
- the **shell** language instructions — Safety options, error handling, shellcheck linting
- the **golang** language instructions — Interfaces, concurrency patterns, error handling
