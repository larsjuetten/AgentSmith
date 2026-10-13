# Consolidated Review 2026-09-23

Three reviews ran in parallel, one per skill: `software-engineer`,
`cli-developer`, and `tech-writer`. Findings were checked against the source
before being merged. Duplicates were merged and severities were adjusted where
the code already mitigates the risk. Findings prefixed `CON-` were found
during consolidation.

## Scope

- Code: `support/src/skillset_support/`, `support/bin/skillset`,
  `support/tests/`, `pyproject.toml`
- CLI surface: subcommands, flags, exit codes, help, output streams
- Documentation: `README.md`, `skills/*/SKILL.md`, `references/**`,
  `prompts/**`, `.github/prompts/`

## Verdict

The tool has a sound design: the lock is regenerated and compared on every
`overview` and `install` run, and installs are staged before being swapped in.
Exit codes are consistent, and JSON on stdout is kept separate from
diagnostics on stderr. Nothing blocks a release. Fix these first: the cwd-first
repository detection (CON-01), the missing argument help texts (CLI-01), and
the style guide that breaks its own rules (TW-02).

## Summary

| ID | Severity | Area | Title |
| --- | --- | --- | --- |
| CON-01 | Medium | Code | Resolved: `repository_root()` misdetects `~/.agents` |
| CLI-01 | Medium | CLI | Resolved: Arguments have no help text; env override hidden |
| TW-02 | Medium | Docs | Resolved: Markdown style guide violates its own list rule |
| TW-01 | Medium | Docs | Resolved: Generated category-index links not explained |
| CLI-03 | Low | CLI | Resolved: Implicit `install` fallback masks typos |
| SE-01 | Low | Code | Resolved: Symlink handling inconsistent between targets |
| CON-02 | Low | CLI | Resolved: Dry-run output ordering is inconsistent |
| CON-03 | Low | Docs | Resolved: Installed-layout tree in README is misaligned |
| TW-03 | Low | Docs | Resolved: Terminology not canonicalized |
| TW-04 | Low | Docs | Resolved: No prerequisites or contributing section |
| CLI-02 | Low | CLI | No shell completion |
| CON-04 | Info | Code | Resolved: Unreachable checks in installer and lock validation |
| CON-05 | Info | Code | Resolved: Category index titles are awkwardly capitalized |
| SE-02 | Info | Code | Resolved: Lock paths are not normalized (defense in depth) |
| SE-03 | Info | Code | Resolved: User regexes are compiled without limits |

## Software Engineering Findings

### CON-01 — Medium — Repository detection prefers the working directory

- Location: [cli.py](../support/src/skillset_support/cli.py#L22-L28)
- Description: `repository_root()` checks `Path.cwd()` first and accepts any
  directory that contains `skills/` and `references/`. The default install
  target `~/.agents` has exactly that layout. If you run `skillset` from
  `~/.agents`, it resolves the wrong root and fails with a misleading
  lock-file error.
- Evidence: `candidates = (Path.cwd(), Path(__file__).resolve().parents[3])`
- Recommendation: Also require `skillset.lock` (or `pyproject.toml`) in the
  candidate, or check the package-relative root first. Add a test that runs
  the CLI from an installed target directory.
- Status: Resolved on 2026-09-24. The source directories were renamed to
  `skills-src/` and `references-src/`, and `repository_root()` now looks for
  those names. The installed layout keeps `skills/` and `references/`, so
  `~/.agents` no longer matches. No regression test was added.

### SE-01 — Low — Symlink handling differs between the two install targets

- Location: [installer.py](../support/src/skillset_support/installer.py#L193-L199),
  [installer.py](../support/src/skillset_support/installer.py#L221)
- Description: The installer rejects a symlink at the references target but
  does not check skill destinations. With `--force` on a symlinked
  `skills/<name>`, the symlink is renamed to the backup and staging is moved
  into place. Then `shutil.rmtree(backup)` raises on the symlink. The command
  reports an error even though the new skill is already installed, and the
  backup is left behind.
- Evidence: `destination.replace(backup)` … `shutil.rmtree(backup)`
- Adjustment: The reviewer rated this High because symlinked ancestors allow
  writes outside the tree. The target comes from `--target`, the environment,
  or `$HOME`, so the user controls it. A symlinked `~/.agents` is a legitimate
  setup, so this is downgraded to Low.
- Recommendation: Apply the same `is_symlink()` check to each skill
  destination. Alternatively, remove the backup with `unlink()` when it is a
  symlink. Add a test that covers this case.
- Status: Resolved on 2026-09-24. `_install_skill()` rejects a symlinked
  `skills/<name>` destination before the exists and `--force` logic, like the
  references target. A symlinked `skills/` directory is still allowed. A test
  covers the case.

### SE-02 — Info — Lock paths are not normalized

- Location: [lockfile.py](../support/src/skillset_support/lockfile.py#L36-L41),
  [installer.py](../support/src/skillset_support/installer.py#L102-L109)
- Description: `load_lock()` accepts any string for `source` and `target`,
  and the installer joins these strings to the root and staging paths.
- Adjustment: The reviewer rated this Medium. However,
  `validate_lock()` ([lockfile.py](../support/src/skillset_support/lockfile.py#L106-L124))
  regenerates the lock from the sources and requires an exact match before
  any install. A tampered lock is therefore rejected. Downgraded to Info.
- Recommendation: Optionally reject absolute paths and `..` segments in
  `_locked_file()` as defense in depth.
- Status: Resolved on 2026-09-24. `_locked_file()` rejects `source` and
  `target` values that are absolute or contain a `..` segment. Parametrized
  tests cover both fields for files and references.

### SE-03 — Info — User-supplied regexes are not bounded

- Location: [installer.py](../support/src/skillset_support/installer.py#L20-L29)
- Description: `--name` and `--category` patterns go straight to
  `re.compile`. The tool runs locally and matches short strings, so the
  denial-of-service risk is negligible.
- Recommendation: No action needed. You could state in the README that
  patterns use `re.search`, which does not anchor them.
- Status: Resolved on 2026-09-24. The README states that filters use
  `re.search`, are unanchored, and need `^...$` for an exact match. No code
  change.

### CON-04 — Info — Unreachable checks

- Location: [installer.py](../support/src/skillset_support/installer.py#L277),
  [lockfile.py](../support/src/skillset_support/lockfile.py#L110-L113)
- Description: `if not str(target)` can never be true for two reasons:
  `_target_path` already rejects an empty `--target`, and `str(Path(""))`
  returns `"."`. In `validate_lock()`, `load_lock()` has already read the
  file, so the `lock file not found` branch cannot run.
- Recommendation: Remove both branches, or read the file once and pass its
  text to both parsing and comparison.
- Status: Resolved on 2026-09-24. Both branches were removed. The function
  signatures are unchanged.

### CON-05 — Info — Category index titles

- Location: [installer.py](../support/src/skillset_support/installer.py#L123)
- Description: `category.capitalize()` produces titles like
  `Coding-clean-code guidance`.
- Recommendation: Use the raw category name in a code span, for example
  ``# `coding-clean-code` guidance``.
- Status: Resolved on 2026-09-24. Index headings use the raw category name
  in a code span. The install test asserts the heading.

## CLI Findings

### CLI-01 — Medium — No argument help; environment override hidden

Merges the original CLI-01 and CLI-04.

- Location: [cli.py](../support/src/skillset_support/cli.py#L48-L64)
- Description: None of the arguments has `help=` text: `--version`,
  `--bump`, `--check`, `--name`, `--category`, `--json`, `--target`,
  `--dry-run`, and `--force`. The `install` subcommand help does not mention
  `SKILLSET_TARGET_DIR`, the regex semantics, or the exit codes. Only the
  README documents them.
- Evidence: `command_parser.add_argument("--name", action="append", default=[])`
- Recommendation: Add `help=` to every argument. Set an `epilog` with
  examples, the environment variable, and the exit codes, and use
  `formatter_class=argparse.RawDescriptionHelpFormatter`.
- Status: Resolved on 2026-09-24. Every argument now has help text. The
  top-level, `overview`, and `install` parsers use
  `RawDescriptionHelpFormatter` with epilogs covering filter semantics,
  examples, `SKILLSET_TARGET_DIR`, and exit codes. No new tests were added.

### CLI-03 — Low — Implicit `install` fallback masks mistakes

- Location: [cli.py](../support/src/skillset_support/cli.py#L70-L81)
- Description: Any first token that is not a known subcommand is rewritten
  to `install <token>`. A typo such as `skillset instal` produces
  `unrecognized arguments: instal` instead of an "unknown command" error. The
  rule also applies to positional tokens, not just to options, although the
  README ([README.md](../README.md#L209-L210)) describes it as "option-only
  invocation".
- Recommendation: Only insert `install` when the first token starts with
  `-`, so the code matches the documented behavior. Optionally print a
  deprecation notice to stderr.
- Status: Resolved on 2026-09-24. `install` is inserted only when there are
  no arguments or the first token is an option other than `-h`/`--help`. A
  typo such as `instal` now fails with argparse's "invalid choice" error and
  exit code 2. No deprecation notice was added.

### CON-02 — Low — Dry-run output ordering

- Location: [installer.py](../support/src/skillset_support/installer.py#L281-L292)
- Description: The references line (`would install references -> …` or
  `skip references …`) is printed before the dry-run header
  (`Skill set:`, `Target:`, `Mode: dry-run`). The header should come first.
- Recommendation: Print the header before calling `_install_references()`.
- Status: Resolved on 2026-09-24. The header is printed first. A test checks
  the output order.

### CLI-02 — Low — No shell completion

- Location: [cli.py](../support/src/skillset_support/cli.py#L37-L67),
  [pyproject.toml](../pyproject.toml)
- Description: The `cli-developer` skill expects bash, zsh, and fish
  completion. This repo-local maintenance tool has none.
- Recommendation: Optional. If you add it, use a `completion <shell>`
  subcommand or `argcomplete`.

## Documentation Findings

### TW-02 — Medium — Style guide violates its own rules

- Location: [markdown-style-guide.md](../references-src/general/markdown-style-guide.md#L14-L39)
- Description: The guide says "Add a single space after the list marker", yet
  every bullet uses `*` followed by three spaces (MD030). It also uses `*`
  while the rest of the repository uses `-` (MD004). The 120-character limit
  in section 2 conflicts with the roughly 80-character target in the active
  markdownlint conventions.
- Recommendation: Normalize to `- ` markers and align the line-length rule
  with the enforced linter configuration. Then bump the version of every
  skill that bundles this reference and regenerate the lock.
- Status: Resolved on 2026-09-24. Bullets use `- ` with one space, and lines
  are wrapped. The 120-character rule was kept by decision. Skill versions
  were not bumped; the lock was regenerated at 0.7.1.

### TW-01 — Medium — Generated category-index links not explained

- Location: [README.md](../README.md#L31-L34),
  [markdown_links.py](../support/src/skillset_support/markdown_links.py)
- Description: The README says each `SKILL.md` links directly to its category
  indexes. Those index files are generated at install time, so the links do
  not resolve in the source tree, and `validate-links` skips the managed
  section. The README does not mention this, so readers see links that look
  broken.
- Recommendation: Add one sentence stating that category indexes are
  generated under `<target>/references/` during installation and are not
  committed.
- Status: Resolved on 2026-09-24. The README now states where category
  indexes are generated and that `validate-links` skips the managed section.

### CON-03 — Low — Installed-layout tree is misaligned

- Location: [README.md](../README.md#L22-L30)
- Description: `SKILL.md` under `skills/<name>/` is indented two spaces and
  lacks the `│` and `└──` guides. As a result it does not visually sit under
  `skills/<name>/`. The tree also does not show that `references/` contains
  both category indexes and reference files.
- Recommendation: Use this layout:

  ```text
  ~/.agents/
  ├── references/
  │   ├── <category>.md            generated category index
  │   └── <locked-reference>.md
  └── skills/
      └── <name>/
          └── SKILL.md
  ```

- Status: Resolved on 2026-09-24. The README uses the recommended layout.

### TW-03 — Low — Terminology not canonicalized

- Location: [README.md](../README.md#L1-L52), [cli.py](../support/src/skillset_support/cli.py#L1),
  `.github/prompts/manage-skillset.prompt.md`
- Description: The documents mix "Agent Skills", "skill set", "skill-set",
  and "skillset". The CLI output prints `Skill set:`, and the module
  docstring uses "skill-set".
- Recommendation: Pick one term for the bundle (for example "skill set" in
  prose and `skillset` for the tool and file names) and apply it everywhere.
  Define "category" and "domain" once, next to each other.
- Status: Resolved on 2026-09-24. Prose, docstrings, help texts, and error
  messages use "skill set"; `skillset` names the tool and files; "Agent
  Skills" names only the format. The README defines category and domain
  together.

### TW-04 — Low — No prerequisites or contributing section

- Location: [README.md](../README.md#L232)
- Description: The Python 3.10 requirement appears only in the last section.
  The README has no prerequisites section and no contributor entry point.
- Recommendation: Add a short "Prerequisites" section near the top. Add a
  "Contributing" pointer to the `/manage-skillset` prompt and the validation
  suite.
- Status: Resolved on 2026-09-24. The README has a "Prerequisites" section
  near the top and a closing "Contributing" section that points to the
  `/manage-skillset` workflow and the validation suite.

## Strengths

- The lock is regenerated and compared before every `overview` and `install`
  run, which prevents drift and tampering.
- Installation is staged: content is written to a temporary directory, then
  swapped in with rollback. Existing content is kept unless `--force` is set.
- Exit codes are clear (`0`, `1`, `2`). `UsageError` maps to exit code 2
  through a custom `ArgumentParser.error`.
- JSON output on stdout is stable, and diagnostics go to stderr.
- The frontmatter parser is strict. Tests cover lock drift, schema errors,
  filters, CLI dispatch, and link validation.
- All nine `SKILL.md` files share a consistent structure and frontmatter.

## Recommended Order

1. CON-01: resolved on 2026-09-24 by renaming the source directories.
2. CLI-01 and CLI-03: resolved on 2026-09-24.
3. TW-02: resolved on 2026-09-24.
4. TW-01, TW-03, TW-04, and CON-03: resolved on 2026-09-24.
5. SE-01 and CON-02: resolved on 2026-09-24.
6. Info items CON-04, CON-05, SE-02, and SE-03: resolved on 2026-09-24.
7. CLI-02: open; optional.
