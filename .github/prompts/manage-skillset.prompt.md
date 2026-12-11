---
name: Manage Skill Set
description: Maintain the repository's versioned skill catalog, category references, and skillset.lock file.
argument-hint: Describe the skills, instructions, categories, or release change
agent: agent
---

# Manage the Versioned Skill Set

Maintain this repository as a reproducible Agent Skill distribution. Treat
skill and instruction frontmatter as authoring input and `skillset.lock` as the
generated release snapshot.

## Workflow

1. Read `README.md`, `skillset.lock`, and the affected source files.
2. Inspect the working tree and preserve unrelated user changes.
3. Apply the requested source changes:
   - Keep profile authoring in `profiles-src/<name>/PROFILE.md`.
   - Manage the shared `support/src/skillset_support/templates/AGENTS.md.j2`
     template and optional `profiles-src/<name>/AGENTS.md.j2` overrides as
     locked assets. Template changes require lock regeneration.
   - Profile bodies start with one H1 and use at most H5; installation
     increments their headings and combines all matching profiles.
   - Keep skill names lowercase kebab-case and equal to their directory names.
   - `metadata.domain`, `metadata.reference-categories`,
     `metadata.script-categories`, and
     `metadata.related-skills` are optional; omit them or use `[]` for no
     values. Use YAML block lists for populated fields, keeping domains and
     reference and script categories sorted and unique. Existing comma-separated
     `related-skills` scalars remain supported.
   - Use only the supported reference categories listed in `README.md`.
   - Keep script-category-provided scripts as regular files under
     `scripts-src/<category>/`; avoid target collisions with skill-local files
     or scripts from another selected category.
   - Use only the supported domains: `architecture`, `documentation`,
     `engineering`, `product-management`, and `workflow`. Engineering
     specialties, including quality-engineering, are not separate domains.
     Give every skill at least one domain; domains define the plugin packages.
   - Keep instruction `categories` as sorted YAML lists.
   - Keep each managed category link in `SKILL.md` aligned with the skill's
     reference categories. With no reference categories, omit the managed
     section or leave it empty.
4. Determine version changes:
   - Bump each changed skill version when its behavior or references change.
   - Use a patch skill-set bump for compatible fixes.
   - Use a minor skill-set bump for additions and compatible features.
   - Use a major skill-set bump for removals or incompatible changes.
5. Regenerate the lock with exactly one of:

   ```bash
   support/bin/skillset lock --bump patch
   support/bin/skillset lock --bump minor
   support/bin/skillset lock --bump major
   support/bin/skillset lock --version VERSION
   ```

6. Review the `skillset.lock` diff. Confirm that skill inventory, resolved
   references, profile templates, versions, and digests changed only as
   intended. Never edit the
   lock manually.
   Installing profiles into an existing AGENTS.md requires `--overwrite`,
   which replaces the entire file; `--merge` is no longer supported.
7. Run the complete validation suite:

   ```bash
   support/bin/skillset lock --check
   ruff format --check support/src support/tests support/bin/skillset
   ruff check support/src support/tests support/bin/skillset
   mypy --strict support/src
   pytest
   support/bin/skillset overview --json
   support/bin/skillset validate-links
   ```

8. Summarize the changes and propose small Conventional Commits in dependency
   order. Do not create commits unless the user explicitly requests them.

## Guardrails

- Do not install from unlocked source discovery.
- Do not weaken digest or metadata validation to make a stale lock pass.
- Do not add per-skill reference overrides; references resolve by category
  intersection.
- Do not migrate or delete files under `prompts/` as part of skill maintenance.
- Do not delete existing user-installed skills unless `--force` was explicitly
  requested.
