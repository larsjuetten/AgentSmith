# Versioned Agent Skills

This repository distributes a reproducible skill set, a versioned bundle of
Agent Skills and installable `AGENTS.md` profiles. Skill, reference, and
profile frontmatter is the authoring source of truth. The generated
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
profiles-src/<name>/PROFILE.md Installable AGENTS.md profiles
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
            └── <locked-reference>.md
```

Each skill bundles every reference file whose categories intersect its own,
installed flat under `references/` (not grouped by category). A skill's
`SKILL.md` links to that shared `references/` directory once per declared
category.

The `references/` directory is generated under
`<target>/skills/<name>/references/` during installation and is not
committed. The managed category links in a source `SKILL.md` therefore
resolve only in an installed tree, and `validate-links` skips that managed
section.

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
flat into `references/` of the skill, once, regardless of how many
categories it shares with the skill.

## Lock File

`skillset.lock` is generated JSON and must be committed. Do not edit it
manually. Its schema is:

```json
{
  "lockVersion": 2,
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
          "target": "references/python.md",
          "digest": "<sha256>",
          "categories": ["coding-python"]
        }
      ]
    }
  ],
  "profiles": [
    {
      "name": "source-code",
      "version": "1.0.0",
      "description": "...",
      "source": "profiles-src/source-code/PROFILE.md",
      "digest": "<sha256>",
      "skills": ["security-reviewer", "software-engineer"]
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

- Patch: compatible fixes to existing skills, references, or profiles.
- Minor: new skills, profiles, categories, or compatible features.
- Major: removals or incompatible metadata, category, CLI, or layout changes.

Also bump an individual skill's `metadata.version` whenever its behavior or
bundled references change, and a profile's `metadata.version` whenever its
instructions or required skills change.

## Overview

Show the complete locked catalog, skills and profiles:

```bash
support/bin/skillset overview
```

Limit the overview to one kind with a subcommand:

```bash
support/bin/skillset overview skills
support/bin/skillset overview profiles
```

Both subcommands accept filters. Filters are Python regular expressions. Each
expression is matched with `re.search`, so it is unanchored and matches
anywhere in the value. Use `^...$` for an exact match, for example
`--name '^software-engineer$'`.

`overview skills` filters by canonical skill name or by category and domain.
A category filter also matches a skill's domains, so `--category engin`
discovers engineering-related skills and their guidance categories:

```bash
support/bin/skillset overview skills --name '^software-engineer$' --category '^code-reviews$'
support/bin/skillset overview skills --category 'coding-(python|golang)'
```

`overview profiles` filters by profile name or by required skill. A `--skill`
filter selects profiles that require at least one matching skill:

```bash
support/bin/skillset overview profiles --name '^source-code$'
support/bin/skillset overview profiles --skill '^test-engineer$'
```

Repeated filters within one dimension use OR semantics. Different filter
dimensions combine with AND.

Use stable JSON for automation. Without a subcommand, `--json` prints one
document with categories, skills, and profiles:

```bash
support/bin/skillset overview --json
support/bin/skillset overview skills --category '^review-technical-documentation$' --json
```

The overview reports the skill set version, categories, skills, individual
versions, domains, descriptions, resolved reference files, and profiles with
their required skills. Diagnostics are written to standard error so JSON on
standard output remains parseable.

## Installation

`install` requires a subcommand: `install skills` installs skill bundles and
`install profiles` installs one profile. Both accept the same filters as the
matching overview subcommand.

Install all locked skills:

```bash
support/bin/skillset install skills
```

Install a selection:

```bash
support/bin/skillset install skills --name '^software-engineer$'
support/bin/skillset install skills --category '^review-technical-documentation$'
```

The default destination is `~/.agents`. Override it explicitly or with
`SKILLSET_TARGET_DIR`:

```bash
support/bin/skillset install skills --target /tmp/agent-skills
SKILLSET_TARGET_DIR=/tmp/agent-skills support/bin/skillset install skills
```

Preview changes without writing:

```bash
support/bin/skillset install skills --category '^coding-python$' --dry-run
```

Existing skill directories are preserved and skipped by default. Use `--force`
to replace selected skills, including their bundled references, from staged
content. This removes stale reference files:

```bash
support/bin/skillset install skills --name '^cli-developer$' --force
```

Prompts are not installed. Older versions installed a shared
`~/.agents/references` directory; the installer reports it and removes it only
with `--force`.

Exit statuses are:

- `0`: success.
- `1`: validation or installation failure, including no matching skills.
- `2`: invalid arguments or regular expressions.

## Profiles

A profile is an `AGENTS.md` file for one kind of directory, such as source
code, tests, documentation, or infrastructure. It tells agents working in
that directory which skills to load. The locked profiles are `docs`,
`infrastructure`, `source-code`, and `test`.

A source profile lives in `profiles-src/<name>/PROFILE.md`, the only file in
its directory. It is not named `AGENTS.md`, so agents working in this
repository do not load profile sources as their own instructions. Its
frontmatter declares `name` (equal to the directory name), `description`,
`metadata.version`, and `metadata.skills`, a duplicate-free list of locked
skill names. Installation keeps the list order, so list the most relevant
skill first. The body must contain one empty
managed section between `<!-- BEGIN MANAGED SKILL REFERENCES -->` and
`<!-- END MANAGED SKILL REFERENCES -->`.

Show the locked profiles:

```bash
support/bin/skillset overview profiles
support/bin/skillset overview profiles --name '^source-code$' --json
```

Install one profile into an existing directory. The `--name` filter is
required, and together with an optional `--skill` filter it must match exactly
one profile:

```bash
support/bin/skillset install profiles --name '^source-code$' --target "$TARGET/src"
```

Installation writes `<target>/AGENTS.md`. It removes the frontmatter, fills
the managed section with the name and description of each required skill,
and wraps the result in profile markers:

```text
<!-- BEGIN SKILLSET PROFILE source-code version=1.0.0 skillset=0.8.0 -->
...
<!-- END SKILLSET PROFILE source-code -->
```

An existing `AGENTS.md` is a collision. The command then exits with status
`1` and names the two options that resolve it:

- `--merge` keeps the file and inserts the profile block at its end, or
  replaces an existing block of the same profile in place. Blocks of other
  profiles and all other content stay unchanged.
- `--overwrite` replaces the whole file.

The command also checks that the required skills are installed in
`<skills-target>/skills`. The skills target is `--skills-target`, else
`SKILLSET_TARGET_DIR`, else `~/.agents`. Missing skills produce a warning;
`--with-skills` installs them and keeps skills that are already installed:

```bash
support/bin/skillset install profiles --name '^test$' --target "$TARGET/tests" \
  --merge --with-skills --skills-target "$TARGET/.agents"
```

Use `--dry-run` to preview the profile and skill actions without writing.
The target must exist and must not be a symlink, and `AGENTS.md` must not be
a symlink.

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
