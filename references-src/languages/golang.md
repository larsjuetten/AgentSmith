---
description: "Go coding standards prioritizing clarity, performance, and idiomatic patterns."
applyTo: "**/*.go"
categories:
  - coding-golang
---
# Go Coding Style Guide

These guidelines define the standards for our Go codebases, prioritizing clarity, performance, and idiomatic Go patterns.

## 1. Code Style & Formatting

*   **gofmt**: All code must be formatted with `gofmt`. This is non-negotiable and should be enforced via git hooks or CI.
*   **Linting**: Use `golangci-lint` for comprehensive linting. Configure it to catch issues early.
*   **Naming Conventions**: Follow Go naming conventions strictly:
    *   Package names are lowercase, concise, and descriptive (e.g., `http`, `json`, not `httpUtil`).
    *   Exported names (public) start with uppercase; unexported (private) start with lowercase.
    *   Avoid redundant names (e.g., use `Reader` not `BufferReader` in package `bufio`).

## 2. Error Handling

*   **Explicit Error Returns**: Always return errors as the last return value. Never panic unless it's a truly unrecoverable condition.
*   **Error Wrapping**: Use `fmt.Errorf("%w", err)` (Go 1.13+) to wrap errors with context while preserving the original error chain.
*   **Error Checking**: Always check and handle errors. Use `if err != nil` explicitly; avoid ignoring errors.
*   **Custom Errors**: For domain-specific errors, define custom error types that implement the `error` interface.

## 3. Interfaces & Composition

*   **Prefer Interfaces**: Use interfaces for abstraction and testability. Keep them small (ideally 1-3 methods).
*   **Composition Over Embedding**: While embedding is allowed, prefer explicit composition to avoid surprising behavior.
*   **Accept Interfaces, Return Structs**: Functions should accept interfaces (for flexibility) and return concrete types.
*   **Isolate External Boundaries**: Put subprocess, HTTP, SDK and filesystem access behind small interfaces so unit
    tests can substitute them and need no real process or network.

## 4. Concurrency

*   **Goroutines**: Use goroutines liberally for concurrent tasks. Always manage their lifecycle clearly (use `sync.WaitGroup` or channels).
*   **Channels**: Prefer channels over shared memory for communication between goroutines.
*   **Avoid Data Races**: Test with the race detector (`go test -race`) and use it for manual runs (`go run -race`).
    Use `sync.Mutex` when necessary for shared state.
*   **Context**: Always pass `context.Context` to functions that may block or perform I/O. Respect context cancellation.

## 5. Testing

*   **Framework**: Use the built-in `testing` package. Avoid heavy external testing frameworks unless absolutely necessary.
*   **Table-Driven Tests**: Write table-driven tests for functions with multiple inputs/outputs. Use `t.Run()` for subtests.
*   **Coverage**: Target at least 80% test coverage for production code. Measure it per package and per function with
    `go test -coverprofile=coverage.out ./...` and `go tool cover -func=coverage.out`, because a package total can hide
    an untested function.
*   **Benchmarks**: Write benchmarks for performance-sensitive code using `BenchmarkXxx` functions.

## 6. Dependencies & Modules

*   **Go Modules**: Use `go mod` for dependency management. Keep `go.sum` in version control.
*   **Vendoring**: Avoid vendoring; rely on Go modules and `go.mod` locks for reproducibility.
*   **Minimal Dependencies**: Be conservative about adding external dependencies. The Go standard library is comprehensive.
