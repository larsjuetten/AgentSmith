---
description: "Shell scripting guidelines for robust, secure, predictable Bash and shell scripts."
categories:
  - coding-shell-scripts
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

## 3. Environment Variables and Defaults

Initialize environment-driven settings once, at the top of the script or in a sourced env file. Functions then use the
result and do not repeat defaults or required-variable checks.

* **Optional settings**: Use `: "${NAME:=default}"`. The colon forms (`:-`, `:=`, `:?`) treat an unset and an empty
  variable alike, so an empty value passed by a CI job or wrapper falls back to the default. The colon-less forms (`-`,
  `=`, `?`) react only to an unset variable; use them only when an empty value is a deliberate setting.
* **Required settings**: Use `: "${NAME:?must be set}"`. The shell prints the variable name before the message, and an
  empty value is rejected as well. With `set -u` alone, an empty value passes and an unset one fails only where it is
  first used, possibly after side effects. A failed `:?` exits the whole script, even inside an `if` condition, so use
  it for initialization and not for a check the caller should handle.
* **All missing at once**: `:?` stops at the first missing variable. When several settings are required, collect the
  missing names and report them together, as `clean-code.md` asks (see the helper below).
* **Derived defaults**: The default word is expanded only when the default is used, so under `set -u` a reference to
  an unset variable inside it fails only on that path. Compute the default inside a guard that tests every input
  instead of substituting `${OTHER:-}`, which builds a malformed value from empty parts.
* **Child processes**: Defaulting does not export. A default set with `:=` or `NAME="${NAME:-default}"` reaches child
  processes only if the variable was already exported or is exported after defaulting, as `APP_CACHE_DIR` is in the
  example below.
* **After initialization**: Validate only what initialization cannot guarantee: that a value is in its allowed set and
  that a required tool exists (`command -v`). Check these in the command that needs them, before its first side
  effect, so commands that do not need the tool do not fail for lack of it. See `clean-code.md` on failing fast.
* **Sourced files**: Start a sourced file that has no shebang with `# shellcheck shell=bash`; otherwise ShellCheck
  reports SC2148. Run `bash -n` on it as well. A `: "${NAME:=default}"` line is not reported as an unused variable, so
  it needs no `SC2034` suppression, unlike a plain assignment.
* **Testing defaults**: Run the script under `env -i PATH="$PATH"` so local variables cannot leak in. Cover the default
  applied, an explicit value winning, an empty value, a derived default with one input missing, and each required
  variable missing. Assert a non-zero status and the variable name in the message, not an exact exit code: the status
  of a failed expansion differs between `bash -c` and a script file.

Example env file:

```bash
# shellcheck shell=bash
: "${APP_REGISTRY:=registry.example.com}"
: "${APP_RUNTIME:=podman}"
: "${APP_TOKEN:?must be set}"
if [[ -n "${APP_VERSION:-}" && -n "${APP_HASH:-}" ]]; then
  : "${APP_IMAGE:=${APP_REGISTRY}/app:${APP_VERSION}-${APP_HASH}}"
fi
: "${APP_CACHE_DIR:=/var/cache/app}"
export APP_CACHE_DIR
```

Example helper that reports every missing variable:

```bash
require_env() {
  local name
  local -a missing=()
  for name in "$@"; do
    [[ -n "${!name:-}" ]] || missing+=("${name}")
  done
  if ((${#missing[@]} > 0)); then
    printf 'error: %s must be set\n' "${missing[@]}" >&2
    return 1
  fi
}

require_env APP_USER APP_TOKEN
```

## 4. Functions & Execution

*   **Functions**: Organize logic into functions. A script should ideally have a `main()` function.
*   **Conditional Statements**: Use `[[ ... ]]` instead of `[ ... ]` or `test` for evaluations in Bash, as it is safer and supports pattern matching.
*   **Command Substitution**: Use `$(command)` instead of backticks `` `command` ``.
*   **No Inline Python**: Do not embed Python interpreter calls directly in shell scripts
  (for example, `python -c '...'`, `python3 -c '...'`, or heredoc Python blocks).
  If Python logic is required, move it into a dedicated `.py` module/script and call
  that file from Bash.

## 5. Error Handling & Output

*   **Error Messages**: Send error messages to standard error (stderr): `echo "Error: ..." >&2`.
*   **Clean Up**: Use `trap` to catch signals (like `EXIT`, `INT`, `TERM`) and clean up temporary files safely.

## 6. Testing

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
