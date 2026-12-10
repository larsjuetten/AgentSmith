---
description: "Conventional Commits specification for all commit messages to enable consistent history and automated changelogs."
categories:
  - git-commits
---
# Conventional Commit Guidelines

We enforce the Conventional Commits specification for all commit messages. This ensures a consistent commit history and enables automated changelog generation.

## 1. Message Format

Every commit message must follow this structure:

```
<type>(<scope>): <description>

[optional body]

[optional footer(s)]
```

*   **Type**: The nature of the change (see list below).
*   **Scope** (Optional): A noun describing the section of the codebase affected (e.g., `auth`, `api`, `parser`).
*   **Description**: A brief summary of the change.

## 2. Commit Types

*   **feat**: A new feature for the user.
*   **fix**: A bug fix for the user.
*   **docs**: Changes to the documentation.
*   **style**: Changes that do not affect the meaning of the code (white-space, formatting, missing semi-colons, etc.).
*   **refactor**: A code change that neither fixes a bug nor adds a feature.
*   **perf**: A code change that improves performance.
*   **test**: Adding missing tests or correcting existing tests.
*   **build**: Changes that affect the build system or external dependencies (example scopes: gulp, broccoli, npm).
*   **ci**: Changes to our CI configuration files and scripts.
*   **chore**: Other changes that don't modify src or test files.
*   **revert**: Reverts a previous commit.

## 3. Writing Guidelines

*   **Imperative Mood**: Use the imperative, present tense: "change" not "changed" nor "changes".
*   **No Capitalization**: Start the description with a lowercase letter.
*   **No Period**: Do not end the description line with a period.
*   **Length**: Keep the subject line (first line) under 50 characters if possible, and definitely under 72 characters.
*   **Breaking Changes**: Must be indicated by an exclamation mark `!` after the type/scope (e.g., `feat(api)!: break backward compatibility`) or as `BREAKING CHANGE:` in the footer.

## 4. Message Content

* **Why Over What**: The diff shows what changed. Use the body to explain why
  when the subject does not make it obvious.
* **Body Only When Needed**: Omit the body when the subject is
  self-explanatory. Always include it for breaking changes, security fixes,
  data migrations, and reverts.
* **Body Format**: Wrap the body at 72 characters, use `-` for bullets, and
  put issue references such as `Closes #42` or `Refs #17` at the end.
* **Leave Out**: Phrases such as "this commit", "I", "we", "now", or
  "currently"; a file name the scope already names; and emoji unless the
  project requires them.
* **Credit In Trailers**: Credit people and tools with trailers such as
  `Co-authored-by:`, not in the subject or body text.

Message-content rules adapted from the `caveman-commit` skill by Julius Brussee
(<https://github.com/JuliusBrussee/caveman>), MIT License.
