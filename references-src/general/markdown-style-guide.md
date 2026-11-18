---
description: "Markdown authoring conventions for consistent, readable, maintainable documentation."
applyTo: "**/*.md"
categories:
  - review-technical-documentation
  - write-markdown
  - write-technical-documentation
---
# Markdown Style Guide

This guide ensures that our Markdown documentation remains consistent,
readable, and easy to maintain.

## 1. Document Structure

- **Single Title**: Each document should start with a single Level 1 header
  (`# Title`).
- **Hierarchy**: Maintain a strict heading hierarchy. Do not skip levels
  (e.g., do not go from `#` directly to `###`).
- **ATX Headings**: Always use ATX-style headings (using `#` symbols) instead
  of Setext-style headings (underlining with `=` or `-`).

## 2. Line Length and Wrapping

- **Wrap at 120 Characters**: Limit line lengths to 120 characters to ensure
  readability in standard editors and split views.
- **Exceptions**: Long URLs, code blocks, and tables can exceed the limit if
  wrapping would break them.

## 3. Formatting

- **Emphasis**: Use asterisks `*` for emphasis (italics) and double asterisks
  `**` for strong emphasis (bold). Avoid underscores `_` for emphasis.
- **Code Spans**: Use backticks `` ` `` for inline code.
- **Code Blocks**: Always specify the language for fenced code blocks to
  enable syntax highlighting (e.g., ```go).

## 4. Lists

- **Unordered Lists**: Use asterisks `*` or hyphens `-` consistently for
  unordered list items.
- **Ordered Lists**: Use numbers followed by a period (e.g., `1.`, `2.`) for
  ordered lists.
- **Spacing**: Add a single space after the list marker.

## 5. Links and Images

- **Descriptive Text**: Link text should be descriptive. Avoid "click here" or
  "link".
- **Relative Paths**: Use relative paths for internal documentation links to
  ensure they resolve correctly in git repositories.

## 6. Linter Compatibility

- **Blank Lines**: Surround headings, lists, tables, and fenced code blocks with
  one blank line, and never leave more than one blank line in a row.
- **Final Newline**: End every file with exactly one newline.
- **No Bare URLs**: Wrap a URL in `<...>` or use a link with descriptive text.
- **Tables**: Put one space on each side of every pipe, including in the
  delimiter row, for example `| --- | --- |`.
- **Repository Configuration**: When the target repository configures a
  Markdown linter, follow its configuration where it differs from this guide.
