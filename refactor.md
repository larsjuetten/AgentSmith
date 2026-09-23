# Plan the Skill-Based Repository Refactor

Research the existing repository and prepare an actionable implementation plan.
Do not implement the refactor until the plan has been reviewed and approved.

Split the work into small, independently verifiable Conventional Commits. Every
commit must leave the repository in a valid state and include its focused
verification steps.

## Target Model

Reorganize the repository as a versioned distribution of self-contained Agent
Skills:

- Install Agent Skills instead of globally installing prompts and instructions.
- Keep `prompts/` as source material for now, but do not install it.
- Discover source skills from `skills/*/SKILL.md` when updating the lock file.
- Install only skills recorded in the committed `skillset.lock` file.
- Install skills to `~/.agents/skills` by default, with an explicit target
  override for tests and alternative locations.

## Metadata Contract

Require every skill to have:

- A lowercase kebab-case `name` that matches its directory.
- A list-valued `metadata.categories` field.
- A list-valued `metadata.domain` field. Preserve the existing domain values
  while allowing a skill to belong to multiple domains.
- An individual semantic version in `metadata.version`.
- A category references section in the `SKILL.md` body with direct relative
  links to the category guidance installed under `references/`.

Require every Markdown file under `instructions/` to retain its existing
`description` and `applyTo` fields and add a list-valued `categories` field.

Allow these categories:

- `development`: implementation, tooling, and test creation.
- `engineering`: architecture, infrastructure, platform, and operations work.
- `documentation`: requirements, planning, and technical writing.
- `review`: evaluation, assurance, and review-resolution workflows.

A skill and an instruction may belong to multiple categories. An instruction
applies to a skill when their category lists intersect.

## Locked Skill Set

Introduce a generated and committed `skillset.lock` as the reproducible
snapshot of the distributable skill set.

Skill and instruction frontmatter remains the authoring source of truth. The
lock file is generated from that metadata and must not be edited manually.

The lock file must contain at least:

- A lock-format version.
- A semantic version for the complete skill set.
- The canonical, deterministically ordered category inventory.
- Every included skill's name, version, source path, domains, and categories.
- The resolved instruction references for every skill.
- A SHA-256 digest for every locked skill and reference source file.

Provide a deterministic command to update the lock after intentional source
changes. Validation and CI must fail when the lock is missing, malformed, or
out of date with the source metadata or content digests.

Installation and overview commands must consume `skillset.lock`; they must not
silently rediscover or resolve a different skill set at runtime. This ensures
that a given skill-set version always produces the same inventory and category
mapping.

Define and document the versioning policy:

- Bump the skill-set patch version for compatible skill or reference fixes.
- Bump the minor version when adding a skill, category, or compatible feature.
- Bump the major version for removals or incompatible metadata, category, CLI,
  or installation changes.
- Bump an individual skill version when that skill's behavior or bundled
  references change.

## Category References

For every installed skill:

- Copy the complete source skill directory.
- Copy all locked instructions whose categories intersect the skill's
  categories into the installed skill's flat `references/` directory.
- Detect reference basename collisions before writing anything.
- Ensure the installed `SKILL.md` contains a deterministic managed category
  references section with direct links to every installed reference.
- Do not mutate source `SKILL.md` files during installation.
- With `--force`, replace the selected skill atomically so stale references do
  not remain. Without `--force`, preserve and skip an existing skill.

The lock file must record the resolved references. Installation must verify
their digests before copying them.

## Installer And Overview

Provide explicit `install` and `overview` subcommands. Preserve the current
option-only invocation as an `install` alias during migration.

Both subcommands must support repeatable filters:

- `--name REGEX`: match canonical skill names using Python regular expressions.
- `--category REGEX`: match individual category values using Python regular expressions.
- Combine repeated filters within one dimension with OR.
- Combine the name and category dimensions with AND.
- Exit with status 1 when valid filters match no locked skills.
- Exit with status 2 for invalid expressions or arguments.

The overview must provide:

- Deterministically ordered, human-readable output by default.
- Stable machine-readable output with `--json`.
- The locked skill-set version and content status.
- Categories and the skills assigned to each category.
- Each skill's name, version, description, domains, categories, and resolved
  references.
- The same filtering semantics used by installation.

Write diagnostics to standard error so JSON on standard output remains valid.

## Repository-Local Maintenance Prompt

Add a tracked VS Code custom prompt at
`.github/prompts/manage-skillset.prompt.md`. It must guide an agent through:

- Adding, removing, or changing a skill.
- Assigning categories and domains.
- Updating category references.
- Deciding which individual skill versions must change.
- Selecting the required semantic skill-set version bump.
- Regenerating `skillset.lock` with the deterministic repository command.
- Reviewing the lock diff for unexpected inventory or reference changes.
- Running all metadata, digest, installer, and Markdown validations.
- Preparing small Conventional Commits without committing automatically.

The prompt is an authoring workflow, not the source of truth. Repository support
code must deterministically enforce all contracts without depending on an agent.

## Validation And Migration

Use one shared catalog and lock implementation for generation, validation,
overview, and installation so these commands cannot interpret metadata
differently. Parse only the first YAML frontmatter block because skill bodies
may contain frontmatter examples.

Validation and lock generation must reject:

- Malformed or unsupported metadata.
- Unsupported categories or domains.
- Duplicate canonical skill names.
- Skill names that do not match their directories.
- Missing or unreadable skill definitions.
- Duplicate reference basenames.
- Missing, unexpected, or changed locked files and digests.
- Category references in `SKILL.md` that do not resolve to the locked reference
  set.

Include these source cleanups in the migration:

- Consolidate `tech-explainer` into the canonical `tech-writer` skill and
  migrate its references.
- Normalize the GitLab skill names to their directory names.
- Repair malformed skill frontmatter.
- Remove the stale `skills/dashboarding` and `skills/promql` entries that have
  no readable `SKILL.md`.

Keep the implementation in typed Python under `support/src` and expose it through
the executable `support/bin/skillset`. Add pytest coverage, Ruff, strict mypy,
lock validation, installer tests, JSON validation, and Markdown link checks to
GitLab CI.

Replace the template README with documentation for:

- The source metadata and category model.
- Individual skill versions and the skill-set version.
- Lock generation, validation, review, and version-bump policy.
- Overview and filter usage.
- Installation destinations, dry runs, overwrite behavior, and exit statuses.
- The repository-local maintenance prompt.
- Migration behavior and breaking changes.

## Planning Deliverable

The plan must:

- Identify exact files and shared functions to add or change.
- Define the complete `skillset.lock` schema with an example.
- Define the source and installed directory layouts.
- Specify the lock update, validation, overview, and installation CLI contracts.
- Explain how category reference links remain correct in installed skills.
- Separate the work into small Conventional Commits in dependency order.
- Give focused automated and manual verification for every commit.
- Call out compatibility risks, migration behavior, and explicit non-goals.

Do not migrate the existing prompts into skills, implement additional agent
backends, or delete legacy user-installed files as part of this refactor.
