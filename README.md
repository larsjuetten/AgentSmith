# Versioned Agent Skills

This repository distributes a reproducible skill set, a versioned bundle of
Agent Skills. Skill and
reference frontmatter is the authoring source of truth. The generated
`skillset.lock` records the exact inventory, category mapping, and content
hashes used by overview and installation commands.

## Prerequisites

- Python 3.10 or newer. The CLI has no third-party runtime dependencies.
- Git, to clone the repository and review `skillset.lock` diffs.
- For development only: the `dev` extras (Ruff, mypy, pytest), installed as
  described in [Development And Validation](#development-and-validation).

## Repository Layout

```text
.github/prompts/              Repository-local maintenance workflows
references-src/               Shared guidance classified by category
prompts/                      Retained source prompts; not installed
support/bin/skillset          Executable repository CLI
support/src/skillset_support/ Shared catalog, lock, and installation logic
support/tests/                Pytest behavior and unit tests
skillset.lock                 Committed release snapshot
skills-src/<name>/SKILL.md    Source skill definitions
```

Installed skills use this layout:

```text
~/.agents/
└── skills/
    └── <name>/
        ├── SKILL.md
        └── references/
            └── <category>/          one per skill category
                └── <locked-reference>.md
```

Each skill bundles its own reference files, grouped by the categories it
declares. A reference file assigned to several of those categories is copied
into each matching category directory. A skill's `SKILL.md` links to its
category directories under `references/`.

Category directories are generated under `<target>/skills/<name>/references/`
during installation and are not committed. The managed category links in a
source `SKILL.md` therefore resolve only in an installed tree, and
`validate-links` skips that managed section.

## Categories And Domains

The skill set uses two classifications:

- A **category** names the kind of guidance a reference file covers. Skills
  and reference files both declare categories.
- A **domain** names the subject area a skill works in. Only skills declare
  domains.

Both may contain multiple values. The supported categories are:

- `coding-clean-code`, `coding-golang`, `coding-python`, `coding-shell-scripts`
- `code-reviews`, `git-commits`, `review-merge-requests`
- `review-technical-documentation`, `write-markdown`,
  `write-technical-documentation`

Skills declare sorted, list-valued `metadata.categories` and
`metadata.domain` fields. Reference files declare a
`categories` list. A reference file is provisioned when at least one of its
categories intersects the selected skill's categories. Installation copies it
into `references/<category>/` of the skill for every shared category.

## Lock File

`skillset.lock` is generated JSON and must be committed. Do not edit it
manually. Its schema is:

```json
{
  "lockVersion": 1,
  "skillsetVersion": "1.0.0",
  "categories": [
    "coding-clean-code",
    "coding-golang",
    "coding-python",
    "coding-shell-scripts",
    "code-reviews",
    "git-commits",
    "review-merge-requests",
    "review-technical-documentation",
    "write-markdown",
    "write-technical-documentation"
  ],
  "skills": [
    {
      "name": "software-engineer",
      "version": "1.0.0",
      "description": "...",
      "source": "skills-src/software-engineer/SKILL.md",
      "domains": ["quality-assurance", "software-engineering", "test-engineering"],
      "categories": [
        "code-reviews",
        "coding-clean-code",
        "coding-golang",
        "coding-python",
        "coding-shell-scripts",
        "git-commits",
        "write-markdown"
      ],
      "files": [
        {
          "source": "skills-src/software-engineer/SKILL.md",
          "target": "SKILL.md",
          "digest": "<sha256>"
        }
      ],
      "references": [
        {
          "name": "python.md",
          "source": "references-src/languages/python.md",
          "target": "references/coding-python/python.md",
          "digest": "<sha256>",
          "categories": ["coding-python"]
        }
      ]
    }
  ]
}
```

Generate the initial lock or set an explicit version:

```bash
support/bin/skillset lock --version 1.0.0
```

Regenerate it with a semantic version bump:

```bash
support/bin/skillset lock --bump patch
support/bin/skillset lock --bump minor
support/bin/skillset lock --bump major
```

Check metadata, source hashes, resolved references, and lock freshness without
writing:

```bash
support/bin/skillset lock --check
```

Versioning policy:

- Patch: compatible fixes to existing skills or references.
- Minor: new skills, categories, or compatible features.
- Major: removals or incompatible metadata, category, CLI, or layout changes.

Also bump an individual skill's `metadata.version` whenever its behavior or
bundled references change.

## Overview

Show the complete locked catalog:

```bash
support/bin/skillset overview
```

Filter by canonical skill name or by category and domain using Python regular
expressions. Each expression is matched with `re.search`, so it is unanchored
and matches anywhere in the value. Use `^...$` for an exact match, for example
`--name '^software-engineer$'`. A category filter also matches a skill's
domains, so `--category engin` discovers engineering-related skills and their
guidance categories:

```bash
support/bin/skillset overview --name '^software-engineer$' --category '^code-reviews$'
support/bin/skillset overview --category 'coding-(python|golang)'
```

Repeated filters within one dimension use OR semantics. Name and category
filter groups combine with AND.

Use stable JSON for automation:

```bash
support/bin/skillset overview --category '^review-technical-documentation$' --json
```

The overview reports the skill set version, categories, skills, individual
versions, domains, descriptions, and resolved reference files. Diagnostics are
written to standard error so JSON on standard output remains parseable.

## Installation

Install all locked skills:

```bash
support/bin/skillset install
```

Install a selection:

```bash
support/bin/skillset install --name '^software-engineer$'
support/bin/skillset install --category '^review-technical-documentation$'
```

The default destination is `~/.agents`. Override it explicitly or with
`SKILLSET_TARGET_DIR`:

```bash
support/bin/skillset install --target /tmp/agent-skills
SKILLSET_TARGET_DIR=/tmp/agent-skills support/bin/skillset install
```

Preview changes without writing:

```bash
support/bin/skillset install --category '^coding-python$' --dry-run
```

Existing skill directories are preserved and skipped by default. Use `--force`
to replace selected skills, including their bundled references, from staged
content. This removes stale reference files:

```bash
support/bin/skillset install --name '^cli-developer$' --force
```

For migration compatibility, option-only invocation still defaults to
`install`. Prompts are not installed. Older versions installed a shared
`~/.agents/references` directory; the installer reports it and removes it only
with `--force`.

Exit statuses are:

- `0`: success.
- `1`: validation or installation failure, including no matching skills.
- `2`: invalid arguments or regular expressions.

## Maintaining The Skill Set

Use the repository-local `/manage-skillset` prompt defined in
`.github/prompts/manage-skillset.prompt.md`. It guides metadata updates, semantic
version selection, lock regeneration, review, and validation.

The prompt assists the workflow, but the repository CLI enforces the contract.
The lock command discovers source files; overview and installation consume only
the committed lock.

## Development And Validation

Install the package and development tools in an isolated environment:

```bash
python -m pip install -e '.[dev]'
```

Run the complete local validation suite:

```bash
support/bin/skillset lock --check
ruff format --check support/src support/tests support/bin/skillset
ruff check support/src support/tests support/bin/skillset
mypy --strict support/src
pytest
support/bin/skillset overview --json
support/bin/skillset validate-links
```

GitLab CI runs the same checks. The repository keeps prompt sources for future
migration, but converting them to skills and supporting additional agent
backends are outside the current scope.

## Contributing

Change skills and reference files through the `/manage-skillset` workflow
described in [Maintaining The Skill Set](#maintaining-the-skill-set). Before
you open a merge request, run the complete validation suite from
[Development And Validation](#development-and-validation) and commit the
regenerated `skillset.lock` together with the source changes.
