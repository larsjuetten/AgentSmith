---
name: commit-series
description: 'Plan or create reviewable Conventional Commit series from completed work.'
metadata:
  version: "1.0.0"
  domain:
    - devops-engineering
    - software-engineering

  reference-categories:
    - git-commits
  triggers: commits, commit series, split changes into commits, commit completed work
  scope: software-engineering
  output-format: implementation-and-resolution-notes
  related-skills: software-engineer, devops-engineer
---

# Commit Series

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Git commit guidance](references/)

<!-- END MANAGED CATEGORY REFERENCES -->

Package completed work into reviewable commits, each with one coherent purpose.
Preserve the final implementation while making the intermediate history usable:
an earlier commit must not depend on code that appears only in a later commit.

This is a repository- and language-independent workflow. Derive tools, runtime
versions, naming, checks, and trailers from the current project's instructions.
Do not copy project-specific commands, identities, paths, or a fixed number of
commits from another repository.

Creating commits requires a user request to commit. If the user asks only for a
plan, provide the proposed grouping without staging or committing.
Splitting existing commits or rewriting history is a separate operation.

## Safety rules

- Follow applicable repository instructions and the user's scope.
- Preserve unrelated edits, existing staging decisions, untracked files, and
  ignored local resources. Ask before changing ambiguous pre-existing staging.
- Never stage secrets, excluded content, or incidental build and test outputs.
  Do not print sensitive content while inspecting changes.
- Do not amend, reset, rebase, discard changes, or rewrite existing commits
  without explicit authorization. Do not use stashing as a default isolation
  mechanism in the user's working tree.
- Keep hooks and signing requirements enabled. Do not alter global Git identity
  or bypass hooks, permissions, approval gates, or policy restrictions.
- Do not push, publish, create tags, or open pull/merge requests unless explicitly
  requested. Permission to commit is not permission to publish.
- If a Git write is denied, report the blocked operation and request the normal
  approval path. Do not try another mechanism to bypass the denial.
- Commit preparation is not permission for unrelated fixes or refactoring.
  Do not silently change behavior to make a proposed split build.

## Workflow

### 1. Establish the baseline

1. Read applicable instructions and the repository's commit conventions.
2. Record the repository root, branch, starting commit, and index state.
3. Inspect staged, unstaged, and untracked changes separately. Distinguish the
   requested work from other edits; clarify uncertain ownership or scope.
4. Check relevant manifests, runtime requirements, test/build commands, hooks,
   and commit-message validation. Reuse checks already established for the work.
5. Record an in-scope path inventory and preservation baseline outside the
   repository: content hashes, additions/deletions, and relevant file modes or
   symlink targets. Keep this local; it must not become a committed artifact.

If nothing is in scope, report that fact rather than making an empty commit.
Do not stage everything merely because the working tree is dirty.

### 2. Design dependency-ordered groups

Identify the purpose and prerequisites of each proposed commit. A typical
sequence might be dependencies, configuration, shared contracts, adapters,
domain behavior, application integration, and documentation. This is an example,
not a mandatory partition.

- Prefer one reviewable reason for each commit, not one commit per file.
- Keep tests with the behavior they verify.
- Keep manifests and lockfiles together.
- Include necessary consumers with API changes and renames.
- Include directly related documentation when practical. Cross-cutting
  documentation and evidence can form a final coherent documentation commit.
- Avoid splitting tightly coupled code merely to reduce line counts.
- Avoid advertising completed behavior in an intermediate commit that does not
  yet implement it.

Briefly announce the grouping and validation approach. Ask only when scope,
ownership, a behavioral change, or a consequential choice needs a decision.

### 3. Stage one group precisely

1. Stage named paths rather than an unrestricted `git add .` or `git add -A`.
2. For partial files, use selective staging or a minimal patch applied only to
   the index with `git apply --cached`. Check applicability first and use unique
   context. Do not temporarily rewrite working files to manufacture the split.
3. Inspect the staged paths and relevant diff hunks. Confirm that tests and
   required callers are present and unrelated changes are absent.
4. Run `git diff --cached --check`.
5. Record the staged tree identity with `git write-tree`.

Do not stage the next group until the current group has passed its checks and
has been committed.

### 4. Validate the actual staged snapshot

Tests in the full working tree can conceal a broken commit because later,
unstaged code is still present. Validate the complete index instead.

1. Create a new, empty, task-owned temporary directory outside the working tree.
2. Export the complete index with `git checkout-index`, using an absolute output
   prefix ending in a path separator. This includes staged additions but excludes
   future untracked and unstaged implementation changes.
3. Run the smallest repository-prescribed checks covering the group from that
   snapshot. For code, include the relevant tests and a build/type check that
   catches integration failures. For documentation, use available documentation
   checks instead of unnecessary code tests.
4. Use supported toolchain versions and existing dependency tooling. Restore
   dependencies only as required by manifest changes or a missing-dependency
   failure; do not introduce new tooling just to package commits.
5. On a required check failure, stop before committing. First check whether the
   group omitted a prerequisite, test fixture, generated file, or caller.
   Change the grouping rather than masking a real dependency.

Use a fresh snapshot for each group so files deleted by later commits cannot
survive from an earlier export. Keep validation outputs out of the user worktree
and do not stage files generated only by validation.

An index export does not include Git metadata or automatically reproduce every
submodule, large-file, or ignored dependency setup. If validation genuinely needs
those, use a documented isolated alternative, such as a temporary detached
worktree populated with exactly the staged changes. Account for checkout
filters and prerequisites; do not copy future changes into the test tree.
Do not use real production mutations as a validation shortcut.

If representative isolation is unavailable, report that limitation and seek
agreement before proceeding without a required staged-snapshot check.

### 5. Commit the verified group

1. Confirm that the branch, current parent commit, and staged tree still match
   what was validated. Stop if concurrent changes invalidate that assumption.
2. Use a Conventional Commit subject describing this group's purpose:
   `type(scope): imperative description`.
3. Follow the repository's subject-length, scope, and body conventions. Explain
   the reason and important constraints in the body when useful.
4. Mark genuine compatibility breaks using the project's convention, such as
   `!` and a `BREAKING CHANGE:` footer. A raised minimum runtime can be a break.
5. Include required trailers from the applicable instructions. Do not invent
   authors or hardcode an identity copied from another project.
6. Commit the staged group with hooks and signing intact.
7. Record the resulting hash and subject. Verify that its tree matches the
   validated staged tree.

If a hook fails or changes files, inspect that specific result and revalidate
before continuing. If a completed commit differs from the validated tree, stop
and report it; do not automatically amend or rewrite it.

Repeat staging, snapshot validation, and committing for the remaining groups.

### 6. Verify the complete series

- List new commits in chronological order from the recorded starting commit.
- Run the repository's commit-message validator over exactly that range and
  verify required trailers.
- Confirm the final committed changes cover the agreed scope without unrelated
  paths, and compare final content, modes, and path inventory with the baseline.
  Account for configured Git filters when comparing blobs to working-tree bytes.
- Run appropriate final integration checks on the committed tree. Reuse valid
  earlier evidence where possible; do not confuse snapshot checks with a full
  final integration check.
- Check index and working-tree status. They should be clean if all original work
  was in scope; otherwise verify and report the intentionally retained changes.
- Remove only explicitly identified, task-owned snapshots and scratch reports.
  Use Git's worktree cleanup commands for registered temporary worktrees.
  Never delete a repository root, shared directory, or user-owned resources.

If preservation checks reveal an unexpected change, stop and report it.
Do not conceal it through resets, amendments, or blanket cleanup.

## Completion report

Return:

1. An ordered list or table of commit hashes and Conventional Commit subjects.
2. A concise validation summary, distinguishing per-snapshot checks from final
   checks and noting any unverified limitations.
3. Confirmation that intended content was preserved, or explicit exceptions.
4. Working-tree status and any deliberately uncommitted work.
5. Publication status, explicitly stating that nothing was pushed when applicable.

Do not claim success for a denied commit, a failed required check, or an
unverified snapshot. A local commit is not publication.
