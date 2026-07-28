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

## 4. Error Handling & Output

*   **Error Messages**: Send error messages to standard error (stderr): `echo "Error: ..." >&2`.
*   **Clean Up**: Use `trap` to catch signals (like `EXIT`, `INT`, `TERM`) and clean up temporary files safely.
