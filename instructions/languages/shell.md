---
description: "Shell scripting guidelines for robust, secure, predictable Bash and shell scripts."
applyTo: "**/*.sh,**/*.bash"
categories:
  - development
  - engineering
  - review
---
# Shell Scripting Guidelines

These guidelines ensure that our Bash and Shell scripts are robust, secure, and predictable.

## 1. Safety Options

Every Bash script must start with the following safety options to fail-fast on errors:

```bash
#!/usr/bin/env bash
set -euo pipefail
IFS=$'\n\t'
```

*   `-e`: Exit immediately if any command returns a non-zero exit code.
*   `-u`: Treat unset variables as errors and exit immediately.
*   `-o pipefail`: Ensure that a pipeline fails if any command in the pipe fails (not just the last one).
*   `IFS=$'\n\t'`: Prevent unexpected word splitting on spaces in loops.

## 2. Variables and Quotes

*   **Always Quote**: Double-quote all variable references to prevent word splitting and glob expansion (e.g., `"$var"` instead of `$var`).
*   **Local Variables**: Always use the `local` keyword for variables declared inside functions to avoid polluting the global scope.
*   **Uppercase vs. Lowercase**: Use uppercase for environment variables (`PATH`, `USER`) and lowercase/snake_case for script-local variables (`file_path`, `count`).

## 3. Functions & Execution

*   **Functions**: Organize logic into functions. A script should ideally have a `main()` function.
*   **Conditional Statements**: Use `[[ ... ]]` instead of `[ ... ]` or `test` for evaluations in Bash, as it is safer and supports pattern matching.
*   **Command Substitution**: Use `$(command)` instead of backticks `` `command` ``.
*   **No Inline Python**: Do not embed Python interpreter calls directly in shell scripts
  (for example, `python -c '...'`, `python3 -c '...'`, or heredoc Python blocks).
  If Python logic is required, move it into a dedicated `.py` module/script and call
  that file from Bash.

## 4. Error Handling & Output

*   **Error Messages**: Send error messages to standard error (stderr): `echo "Error: ..." >&2`.
*   **Clean Up**: Use `trap` to catch signals (like `EXIT`, `INT`, `TERM`) and clean up temporary files safely.

## 5. Testing

*   **Linting**: Use [shellcheck](https://www.shellcheck.net/) to catch common mistakes and style issues. Integrate into CI/CD pipelines (all scripts MUST pass shellcheck with no warnings).
*   **Unit Testing**: Write tests using [bats](https://bats-core.readthedocs.io/) (Bash Automated Testing System) or [shunit2](https://shunit2.readthedocs.io/) for shell script testing.
    *   Test function behavior in isolation (mocking external commands where necessary).
    *   Cover error paths and edge cases (empty input, large input, special characters).
*   **Coverage Target**: Aim for minimum 80% code coverage (excluding trivial setup/cleanup code).
*   **Example**: Create a `tests/` directory with `.bats` files (e.g., `tests/lib.bats` to test `lib.sh`).

```bash
# Example bats test
@test "validate_input rejects empty string" {
  run validate_input ""
  [ "$status" -eq 1 ]
  [[ "$output" == *"Error"* ]]
}
```
