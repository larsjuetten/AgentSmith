---
name: Manage Skill Set
description: Maintain the repository's versioned skill catalog, category-based references, AGENTS.md profiles, and skillset.lock file.
argument-hint: Describe the skills, references, or release change
agent: agent
---

# Manage the Versioned Skill Set

Maintain this repository as a reproducible skill set. Treat skill and
reference frontmatter as authoring input and `skillset.lock` as the generated
release snapshot.

Skills live in `skills-src/<name>/SKILL.md`; shared reference files live under
`references-src/`. References resolve by category: a skill receives every
reference file whose `categories` intersect the skill's `metadata.categories`.
Installation writes `<target>/skills/<name>/` including a flat
`references/` directory holding every matching reference file (not grouped by
category). The default target is `~/.agents`.

Profiles live in `profiles-src/<name>/PROFILE.md`; never name a source
`AGENTS.md`, because agents would load it as instructions for this
repository. Profile installation
renders one profile to `<target>/AGENTS.md` and fills its managed skill
section with the locked descriptions of its `metadata.skills`.

## Workflow

1. Read `README.md`, `skillset.lock`, and the affected source files.
2. Inspect the working tree and preserve unrelated user changes.
3. Apply the requested source changes:
   - Keep skill names lowercase kebab-case and equal to their directory names
     under `skills-src/`.
   - Keep `metadata.categories` and `metadata.domain` as sorted, duplicate-free
     YAML lists of supported values.
   - Keep the other required skill metadata valid: `metadata.version` as a
     semantic version, `metadata.triggers`, `metadata.related-skills`, and a
     supported `metadata.scope` and `metadata.output-format`.
   - Give every reference file under `references-src/` a `description` and a
     sorted, duplicate-free `categories` list of supported values, and keep
     `applyTo` current.
   - Keep reference basenames unique across `references-src/`, and keep
     source skills free of `references/<reference-basename>` entries that
     would collide with a generated reference file.
   - Keep the managed section between
     `<!-- BEGIN MANAGED CATEGORY REFERENCES -->` and
     `<!-- END MANAGED CATEGORY REFERENCES -->` in each `SKILL.md` aligned
     with `metadata.categories`: exactly one
     `references/` link per category. These links resolve
     only in an installed tree, so `validate-links` skips that section.
   - Keep each profile the only file in `profiles-src/<name>/`, with `name`
     equal to the directory name, a `description`, a semantic
     `metadata.version`, and a duplicate-free `metadata.skills` list of
     existing skill names. The list order is kept in the installed profile,
     so list the most relevant skill first.
   - Keep exactly one empty managed section between
     `<!-- BEGIN MANAGED SKILL REFERENCES -->` and
     `<!-- END MANAGED SKILL REFERENCES -->` in each profile; installation
     fills it.
4. Determine version changes:
   - Bump a skill's `metadata.version` whenever its behavior or bundled
     references change, including changes to its categories or to a
     reference file in one of its categories.
   - Bump a profile's `metadata.version` whenever its instructions or
     `metadata.skills` change.
   - When releasing, use a patch skill set bump for compatible fixes to
     existing skills, references, or profiles.
   - Use a minor skill set bump for new skills, profiles, categories, or
     compatible features.
   - Use a major skill set bump for removals or incompatible metadata,
     category, CLI, or layout changes.
5. Regenerate the lock. Without a release, keep the current skill set
   version:

   ```bash
   support/bin/skillset lock
   ```

   When releasing, use exactly one of:

   ```bash
   support/bin/skillset lock --bump patch
   support/bin/skillset lock --bump minor
   support/bin/skillset lock --bump major
   support/bin/skillset lock --version X.Y.Z
   ```

6. Review the `skillset.lock` diff. Confirm that skill inventory, categories,
   resolved references, versions, and digests changed only as intended. Never
   edit the lock manually.
7. Run the complete validation suite:

   ```bash
   support/bin/skillset lock --check
   support/bin/skillset validate
   ruff format --check support/src support/tests support/bin/skillset
   ruff check support/src support/tests support/bin/skillset
   mypy --strict support/src
   pytest
   support/bin/skillset overview --json
   support/bin/skillset profiles overview --json
   support/bin/skillset validate-links
   ```

8. Summarize the changes and propose small Conventional Commits in dependency
   order. Do not create commits unless the user explicitly requests them.

## Guardrails

- Do not install from unlocked source discovery.
- Do not weaken digest or metadata validation to make a stale lock pass.
- Do not commit generated category indexes; installation generates them.
- Do not migrate or delete files under `prompts/` as part of skill maintenance.
- Do not delete existing user-installed skills unless `--force` was explicitly
  requested. `--force` replaces the selected skills and the whole shared
  references directory, removing stale reference files and category indexes.
