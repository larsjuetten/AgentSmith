# Versioned Agent Skills

This repository distributes a reproducible skill set, a versioned bundle of
Agent Skills and installable `AGENTS.md` profiles. Skill, reference, and
profile frontmatter is the authoring source of truth. The generated
`skillset.lock` records the exact inventory, category mapping, and content
hashes used by overview and installation commands.

## Table Of Contents

- [Prerequisites](#prerequisites)
- [Repository Layout](#repository-layout)
- [Categories And Domains](#categories-and-domains)
- [Commit-Series Workflow](#commit-series-workflow)
- [Skill Assimilation](#skill-assimilation)
- [Jira Story Management](#jira-story-management)
- [GitHub Pull Request Creation](#github-pull-request-creation)
- [GitLab Merge Request Review](#gitlab-merge-request-review)
- [Skill Enhancement From Session Knowledge](#skill-enhancement-from-session-knowledge)
- [Terse Communication](#terse-communication)
- [Lock File](#lock-file)
- [Overview](#overview)
- [Terminal Output](#terminal-output)
- [Installation](#installation)
- [Plugin Packages](#plugin-packages)
- [Profiles](#profiles)
- [Maintaining The Skill Set](#maintaining-the-skill-set)
- [Development And Validation](#development-and-validation)

## Prerequisites

- Python 3.10 or newer, with the package's runtime dependencies installed:
  Jinja2 for document templates, markdown-it-py for Markdown heading parsing,
  and Rich for terminal output. Run `python -m pip install -e .` in an
  isolated environment before using the repository CLI.
- Git, to clone the repository and review `skillset.lock` diffs.
- For development only: the `dev` extras (Ruff, mypy, pytest), installed as
  described in [Development And Validation](#development-and-validation).

## Repository Layout

```text
.github/prompts/              Repository-local maintenance workflows
.github/workflows/            GitHub Actions validation
profiles-src/<name>/PROFILE.md Installable AGENTS.md profiles
profiles-src/<name>/AGENTS.md.j2 Optional profile template override
references-src/               Shared guidance classified by category
scripts-src/<category>/       Shared scripts classified by script category
prompts/                      Retained source prompts; not installed
support/bin/skillset          Executable repository CLI
support/src/skillset_support/ Shared catalog, lock, and installation logic
support/src/skillset_support/templates/AGENTS.md.j2 Shared document template
support/tests/                Pytest behavior and unit tests
skillset.lock                 Committed release snapshot
skills-src/<name>/SKILL.md    Source skill definitions
skills/                       Locally rendered domain plugin packages; ignored
```

Installed skills use this layout:

```text
~/.agents/
└── skills/
    └── <name>/
        ├── SKILL.md
        ├── scripts/
        │   └── <locked-shared-script>
        └── references/
            └── <locked-reference>.md
```

Each skill bundles every reference file whose categories intersect its own,
installed flat under `references/` (not grouped by category). A skill's
`SKILL.md` links to that shared `references/` directory once per declared
category.

Scripts in `scripts-src/<category>/` are bundled into each skill declaring
that script category, flat under `scripts/`, alongside skill-specific files.
Only regular files are supported; unknown categories, symlinks, nested
directories and conflicting script targets are rejected. The lock records
each source, target and digest; installation and plugin rendering verify and
copy the same locked content to each selected skill. A local improvement in
one installed copy does not update other copies.

The `references/` directory is generated under
`<target>/skills/<name>/references/` during installation and is not
committed. The managed category links in a source `SKILL.md` therefore
resolve only in an installed tree, and `validate-links` skips that managed
section.

## Categories And Domains

The skill set uses three classifications:

- A **reference category** names the kind of guidance a reference file covers.
  Skills select reference categories to include that guidance.
- A **script category** selects scripts independently of reference categories.
- A **domain** names the subject area a skill works in. Only skills declare
  domains. The supported domains are `architecture`, `documentation`,
  `engineering`, `product-management`, and `workflow`.

Engineering combines software, DevOps, security, testing, and
quality-engineering. These specialties are not separate domain values.
Cloud architecture belongs to `architecture`, while infrastructure
implementation belongs to `engineering`.

Workflow skills include GitHub pull request creation, GitLab merge request
discussions, and commit-series management. Jira story management belongs to
`product-management`, and skill maintenance belongs to `documentation`.

Skills may declare multiple reference categories. The supported categories are:

- `coding-clean-code`, `coding-golang`, `coding-python`, `coding-shell-scripts`
- `code-reviews`, `git-commits`, `gitlab-cli`, `review-merge-requests`
- `review-technical-documentation`, `write-markdown`,
  `write-technical-documentation`

Skills may declare sorted, list-valued `metadata.reference-categories` and
`metadata.domain` fields. Both are optional: omit them or use `[]` for no
values. Non-empty values use YAML block lists and must remain sorted, unique,
and supported. Reference files still require a non-empty `categories` list.
A reference file is provisioned when at least one of its categories intersects
the selected skill's reference categories. Installation copies it flat into
`references/` of the skill, once, regardless of how many categories match.

Skills may also declare sorted, unique `metadata.script-categories` values
using YAML block lists. This field is optional and may be omitted or empty.
The supported script category is `gitlab-cli`. A matching category bundles
all regular files in its `scripts-src/<category>/` directory. Reference and
script categories are independent, even when they share the same name.

A skill without reference categories receives no shared references and may
omit its managed category references section. If present, that section must
contain no reference links. Every distributed skill must declare exactly one
domain. `render plugins` rejects skills with no domain or multiple domains,
preventing omissions and duplicate names during bulk installation. Skills
without a domain remain selectable by name and in unfiltered listings.

`metadata.related-skills` is also an optional list; omit it or use `[]` when
there are no related skills. Existing comma-separated scalar values remain
supported for compatibility. This field is informational and does not install
dependencies. `metadata.version` is still required.

The former skill field `metadata.categories` is no longer accepted; rename it
to `metadata.reference-categories`. Lock files and overview JSON retain their
`categories` fields for references; script selections are reported separately
as `scriptCategories`.

Domains are also the boundaries of the distributable plugin packages; see
[Plugin Packages](#plugin-packages).

### Frontmatter Keys

Validation accepts only the keys below and rejects all others, so a misspelled
or retired key cannot be ignored silently.

| Document | Top-level keys | `metadata` keys |
| --- | --- | --- |
| Skill | `name`, `description`, `argument-hint`, `license`, `compatibility`, `allowed-tools` | `version`, `domain`, `reference-categories`, `script-categories`, `related-skills` |
| Reference | `description`, `categories` | none |
| Profile | `name`, `description` | `version`, `skills` |

The retired skill keys `metadata.triggers`, `metadata.scope` and
`metadata.output-format`, and the reference key `applyTo`, are no longer
accepted. They were not read by the installer, the lock or the overview.
Agents choose a skill from its `description` alone, so write that text as
what the skill does followed by `Use when` and the requests it should handle.
Frontmatter supports plain or quoted single-line scalars, YAML block lists,
and explicit empty lists (`[]`). A list key with no items also represents an
empty list. Non-empty inline lists are not supported. Block scalars such as
`>` and `|` and duplicate keys fail validation.

## Commit-Series Workflow

The [commit-series skill](skills-src/commit-series/SKILL.md) packages completed
work into reviewable, dependency-ordered Conventional Commits. It is cataloged
under the `workflow` domain and the `git-commits` reference
category, and can be discovered and installed like any other skill:

```bash
support/bin/skillset overview skills --name '^commit-series$'
support/bin/skillset install skills --name '^commit-series$'
```

## Skill Assimilation

The [borg-assimilate skill](skills-src/borg-assimilate/SKILL.md) analyzes a
skill at a local path and proposes reference categories and integration
targets. The user confirms the categories, chooses whether to enhance existing
skills or create new ones, and approves a change plan before any edits.
Source files remain unchanged, and reuse is subject to applicable permissions
and attribution requirements.

```text
Assimilate ./external-skill into the skill framework at ./agents.
```

```bash
support/bin/skillset overview skills --name '^borg-assimilate$'
support/bin/skillset install skills --name '^borg-assimilate$'
```

## Jira Story Management

The [manage-jira-stories skill](skills-src/manage-jira-stories/SKILL.md)
creates and updates Jira Stories from local files, GitLab issues or interactive
Q&A. Supply the Jira project, epic choice and labels explicitly per request;
explicit no-epic and empty-label choices are supported.

```text
Create Stories from ./stories/access.md and the supplied GitLab issue.
Jira project EXAMPLE, epic EXAMPLE-42, labels [platform].

Develop a Story through Q&A, then create it in project EXAMPLE,
no epic, labels [].

Update EXAMPLE-73 from the supplied file. Project EXAMPLE,
epic EXAMPLE-42, labels [platform]. Show proposed changes first.
```

For updates, the skill asks whether to extend or replace existing labels and
requires confirmation of proposed field changes. Sources are not overwritten;
a GitLab backlink comment is offered but requires an explicit request.
GitLab source reads and requested backlinks use `glab`, not Telecontext;
the Jira integration is unchanged. The skill bundles a read-only, paginated
[issue lookup helper](scripts-src/gitlab-cli/lookup-issues.sh)
and can propose a tested improvement to its locally installed script for
the user's approval.
The final results table links Jira Stories to available counterparts or files,
identifies Q&A-only sources and reports partial or failed outcomes.

```bash
support/bin/skillset overview skills --name '^manage-jira-stories$'
support/bin/skillset install skills --name '^manage-jira-stories$'
```

## GitHub Pull Request Creation

The [create-github-pull-request skill](skills-src/create-github-pull-request/SKILL.md)
uses `gh` to create a pull request from a reviewed branch. It checks for an
existing pull request and verifies the result. Pushing a branch requires
separate approval; a draft is created only when requested.

```text
Create a GitHub pull request for this branch against main.
```

```bash
support/bin/skillset overview skills --name '^create-github-pull-request$'
support/bin/skillset install skills --name '^create-github-pull-request$'
```

To install a freshly rendered copy with `gh`, run from the repository root:

```bash
support/bin/skillset render plugins
gh skill install . create-github-pull-request --from-local --scope user
```

Add `--force` to replace an existing installation. Rendering replaces the
previously generated contents of `skills/`.

## GitLab Merge Request Review

Two skills cover both sides of a GitLab merge request review. The
[create-gitlab-merge-request-discussion skill](skills-src/create-gitlab-merge-request-discussion/SKILL.md)
is for the reviewer: it reviews a merge request, keeps a verified findings
table, and creates inline discussions and follow-up issues when asked. The
[resolve-gitlab-merge-request-discussion skill](skills-src/resolve-gitlab-merge-request-discussion/SKILL.md)
is for the author: it walks through the discussions and implements accepted
fixes. Both write to GitLab only on explicit request and never resolve threads.
Both use the authenticated `glab` CLI instead of the Telecontext MCP server.
They require Bash and `glab` authenticated for the hostname in the MR URL;
missing access is reported rather than routed through another provider.

Each skill bundles a read-only, fully paginated lookup helper:
[MR lookup](scripts-src/gitlab-cli/lookup-mr.sh)
and [discussion lookup](scripts-src/gitlab-cli/lookup-discussions.sh).
The helpers take an explicit hostname, numeric project ID and MR IID; run
them with Bash from the skill directory. The skills assume a project-local
installation. For a reproducible lookup gap, they can test a proposed fix
and ask the user to approve it before changing the local script. They do
not bump versions, update other copies or change the skill package source;
package maintainers propagate useful fixes manually. Reinstallation may
replace a local improvement. Approval does not authorize other project edits,
remote writes or publication.

```text
Review https://gitlab.example.com/group/project/-/merge_requests/17 and show
the findings table.

Make sure finding 1 is still valid, then comment on it as an inline discussion.

File a follow-up issue for finding 8 and add a pointer comment to the merge
request. Then update the table.
```

The creation skill bundles the code-review and merge request guidance and is
required by the `source-code` profile.

```bash
support/bin/skillset overview skills --category '^workflow$'
support/bin/skillset install skills --category '^workflow$'
```

## Skill Enhancement From Session Knowledge

The
[skill-enhancement-by-session-knowledge skill](skills-src/skill-enhancement-by-session-knowledge/SKILL.md)
maintains this repository from experience. It inventories the skills and
references a work session used, compares installed copies with their sources,
derives corrections and additions, verifies them against the source of truth,
and applies the ones you select through the procedure in
[manage-skillset.prompt.md](.github/prompts/manage-skillset.prompt.md). It
changes sources, never installed copies, keeps the guidance free of
session-specific facts, and commits only when asked.

```text
Analyze this session: list the skills and references we used, check them
against the agents repository, and propose improvements.

Apply bundles B1 and B3, bump versions per the README, and propose a commit
series.
```

It is not part of any profile. Install it explicitly:

```bash
support/bin/skillset overview skills --name '^skill-enhancement-by-session-knowledge$'
support/bin/skillset install skills --name '^skill-enhancement-by-session-knowledge$'
```

## Context Usage

The [context-usage skill](skills-src/context-usage/SKILL.md) renders a compact
dashboard from observed session events, including skill loads, prompt snapshots,
tool calls, and identifiable MCP invocations. It requires Node.js and the
current session log; use the host's `troubleshoot` skill when available, or
provide the log path.

Discover and install the skill:

```bash
support/bin/skillset overview skills --name '^context-usage$'
support/bin/skillset install skills --name '^context-usage$'
```

## Terse Communication

The [terse-communication skill](skills-src/terse-communication/SKILL.md)
is an opt-in language mode for existing skills and profiles, not a separate
review workflow. Once activated, it shortens replies, review comments, commit
messages, merge request text, documentation, and other task prose.

`lite` removes filler while keeping full sentences; `full` also permits
fragments where the task's format allows them. Existing severity scales,
required tables and fields, evidence, links, approvals, and verification
steps remain unchanged. Code, commands, identifiers, error strings, and
machine-readable records stay exact. Security warnings, irreversible-action
confirmations, and wording that would otherwise become ambiguous use full
sentences.

Installing the skill alone does not activate it. Enable it on request, or
combine the [terse profile](profiles-src/terse/PROFILE.md) with other profiles
to make it the session default in the installed `AGENTS.md`. The active level
applies across skill changes and is passed to delegated workers. Say
"normal mode" or "stop terse" to disable it until explicitly re-enabled or
the session ends. Without active terse mode, existing language rules apply.

The skill adapts the communication and review wording guidance from the
MIT-licensed [caveman project](https://github.com/JuliusBrussee/caveman) and
bundles its attribution notice.

```text
Use terse lite for this session, including reviews and documentation.

Review this diff using the usual review skill and format.

Normal mode.
```

```bash
support/bin/skillset overview skills --name '^terse-communication$'
support/bin/skillset install skills --name '^terse-communication$'
```

Preview combining terse mode with source-code and documentation profiles:

```bash
support/bin/skillset install profiles --name '^(source-code|docs|terse)$' \
  --target "$TARGET" --with-skills --skills-target "$TARGET/.agents" \
  --dry-run --content
```

After reviewing the preview, omit `--dry-run --content` to install. For an
existing `AGENTS.md`, follow the
[profile merge and overwrite guidance](#merge-overwrite-and-skill-installation).
Select all profiles you want to keep; selecting `terse` alone includes only
its language instructions and required skill.

```bash
support/bin/skillset install profiles --name '^(source-code|docs|terse)$' \
  --target "$TARGET" --with-skills --skills-target "$TARGET/.agents"
```

## Lock File

`skillset.lock` is generated JSON and must be committed. Do not edit it
manually. Its schema is:

```json
{
  "lockVersion": 3,
  "skillsetVersion": "1.0.0",
  "profileTemplate": {
    "source": "support/src/skillset_support/templates/AGENTS.md.j2",
    "digest": "<sha256>"
  },
  "categories": [
    "coding-clean-code",
    "coding-golang",
    "coding-python",
    "coding-shell-scripts",
    "code-reviews",
    "git-commits",
    "gitlab-cli",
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
      "domains": ["engineering"],
      "categories": [
        "code-reviews",
        "coding-clean-code",
        "coding-golang",
        "coding-python",
        "coding-shell-scripts",
        "git-commits",
        "write-markdown"
      ],
      "scriptCategories": [],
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
      "skills": ["security-reviewer", "software-engineer"],
      "template": null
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

## Terminal Output

Human-readable output is colorized automatically in terminals:

- Blue headings and metadata labels.
- Green successful actions and validation results.
- Cyan planned actions and help text.
- Yellow skipped actions, removals, and warnings.
- Red errors; diff additions are green, removals red, and hunk headers cyan.

Redirected or piped output stays plain. Set `NO_COLOR=1` to disable all
terminal styling. JSON output and previewed file contents are never styled.
Results go to stdout; warnings and errors go to stderr.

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

`overview skills` filters by canonical skill name, reference or script category,
and domain. A category filter also matches a skill's domains, so `--category engin`
discovers engineering-related skills and their guidance categories:

```bash
support/bin/skillset overview skills --name '^software-engineer$' --category '^code-reviews$'
support/bin/skillset overview skills --category 'coding-(python|golang)'
support/bin/skillset overview skills --category '^engineering$'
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

The overview reports the skill set version, reference and script categories,
skills, individual
versions, domains, descriptions, resolved reference files, and profiles with
their required skills. Human-readable skill and profile sections share the
same terminal colors; redirected output remains plain by default. JSON output
never includes terminal formatting. Diagnostics are written to standard error
so JSON on standard output remains parseable.

## Installation

`install` requires a subcommand: `install skills` installs skill bundles and
`install profiles` combines matching profiles. Both accept the same filters as the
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
support/bin/skillset install skills --name '^cli-developer$' --dry-run --content
support/bin/skillset install skills --name '^cli-developer$' --force --dry-run --diff
```

Dry runs list every file that would be copied (with source and destination),
created, overwritten, or removed. `--content` displays the proposed complete
file contents; `--diff` (also accepted as `-diff`) displays unified diffs against
the current destination, using `/dev/null` for new or removed files. Both
options require `--dry-run` and can be combined. Unchanged files are reported
as having no content changes; binary files are identified without text diffs.
Symlink and non-regular destinations are listed without reading them for diffs.
Terminal diffs use green additions, red removals, cyan hunk headers, and bold
file headers. Piped or redirected output stays plain; set `NO_COLOR=1` to
disable terminal diff styling.

Skill previews honor the same selection and collision rules as installation:
skipped skills have no proposed content or diff. With `--force`, the preview
also lists stale skill files and legacy shared references that would be removed.
No target directories, staging files, or backups are created during a dry run.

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

## Plugin Packages

`render plugins` builds one [Agent Plugins 1.0](https://agent-plugins.org/specification)
package per domain from the committed lock:

```bash
support/bin/skillset render plugins
support/bin/skillset render plugins --domain '^engineering$' --output /tmp/plugins
```

The default output is `skills/`, which is ignored by Git:

```text
skills/
├── architecture/
│   ├── plugin.json
│   └── skills/<skill-name>/
│       ├── SKILL.md
│       └── ...locked files and bundled references...
├── documentation/
├── engineering/
├── product-management/
└── workflow/
```

Each `plugin.json` uses the domain as plugin name and the skill set version
from `skillset.lock` as version. Each skill appears in exactly one package.

The rendered copies differ from the sources in two ways; sources and
`install skills` are unchanged:

- `SKILL.md` frontmatter is converted to the
  [Agent Skills](https://agentskills.io/specification) format. List-valued
  metadata becomes comma-separated strings, and the client-specific
  `argument-hint` moves to `metadata.argument-hint`.
- A link to a skill outside the package is replaced by its link text, because
  the other package may not be installed.

The renderer verifies the lock and every source digest first. It then rejects
non-portable names or descriptions, skills without exactly one domain, and
local links that are missing or leave the plugin root. Output is written to a
staging directory and replaces the output directory only after every package
succeeds. A non-empty output directory that `render plugins` did not create
is never replaced.

The sources and lock file are committed; the rendered packages are not.
You can still render and inspect them locally using the commands above.
GitHub Actions also renders them during validation and stores the result as a
job artifact.

After a push to `main` changes `skillsetVersion`, GitHub Actions publishes the
reviewed commit once validation and tests pass. It validates the packages,
creates a release-only commit containing the rendered artifact, tags that
commit `vX.Y.Z`, and creates a GitHub release. The release commit's parent is
the tested source commit; it is not added to `main`. The publish job needs
contents write access and permission to create tags under repository rules.
The first release under this workflow requires a version-changing merge.
The default branch never contains rendered packages, so consumers that read
only that branch must use another distribution mechanism. For named skills,
`gh skill install` resolves the latest release before the default branch.

An existing tag is never overwritten. A rerun resumes publication only if the
tag points to a release commit with the same parent and package tree; otherwise
the job fails. If a release must be withdrawn, follow the repository's release
and tag protection policy rather than moving its tag. A release covers the
whole repository, so all domain packages share the tag.

## Profiles

A **profile** is an authored set of directory instructions and required
skills. A **template** composes those instructions into the installed
`AGENTS.md` document. Profiles cover source code, tests, documentation,
infrastructure, product management, and terse replies; the locked names are
`docs`, `infrastructure`, `product-management`, `source-code`, `terse`, and
`test`.

For example, combine production-code and testing guidance in one directory:

```bash
support/bin/skillset install profiles --name '^(source-code|test)$' \
  --target "$TARGET/src" --with-skills --parallel-skills
```

All matching profiles are included. Repeated `--name` expressions use OR;
`--skill` filters the profiles by their required skills, not the skills to
include within a profile. `--name` remains required. An empty selection is
an error.

### Profile Sources And Heading Structure

A source profile lives in `profiles-src/<name>/PROFILE.md`. It is not named
`AGENTS.md`, so agents working in this repository do not load source profiles
as their own instructions. Its frontmatter declares `name` (equal to the
directory name), `description`, `metadata.version`, and `metadata.skills`,
a duplicate-free list of locked skill names.

The body must start with exactly one top-level H1 and contain one empty
managed section between `<!-- BEGIN MANAGED SKILL REFERENCES -->` and
`<!-- END MANAGED SKILL REFERENCES -->`. Optional
`profiles-src/<name>/AGENTS.md.j2` is the only other permitted profile file.

The installed document has one H1, followed by each profile's body with its
headings incremented: H1 becomes H2, H2 becomes H3, and so on. ATX (`#`) and
Setext (underlined) headings are supported. Code examples are not changed;
multiline Setext headings become single-line ATX headings. H6 source
headings are rejected with a source/line diagnostic rather than producing H7.

Profiles are ordered by canonical name. Each distinct required skill receives
one H2 section containing its locked usage description and applicable profile
names. Skills retain first-seen order across the profiles' metadata lists.
The profile-local managed lists link to these sections; working rules and
other authored prose stay in their original profile bodies.

Show the locked profiles:

```bash
support/bin/skillset overview profiles
support/bin/skillset overview profiles --name '^source-code$' --json
```

Install a single profile into an existing directory:

```bash
support/bin/skillset install profiles --name '^source-code$' --target "$TARGET/src"
```

For Jira story management, install the product-management profile and its
required skill. The profile explicitly lists `manage-jira-stories`; it does not
automatically include other skills in the product-management domain:

```bash
support/bin/skillset install profiles --name '^product-management$' \
  --target "$TARGET" --with-skills --skills-target "$TARGET/.agents"
```

Profile installation writes `<target>/AGENTS.md`. With `--with-skills`, required
skills are also installed separately. Frontmatter is removed from the profile.
Each included profile body retains provenance markers:

```text
<!-- BEGIN SKILLSET PROFILE source-code version=1.0.0 skillset=1.0.0 -->
...
<!-- END SKILLSET PROFILE source-code -->
```

### Template Management

The shared template is
[`support/src/skillset_support/templates/AGENTS.md.j2`](support/src/skillset_support/templates/AGENTS.md.j2).
It is included in the Python package and managed as a locked source asset.
To customize it for a profile, copy it to that profile's directory as
`AGENTS.md.j2`, edit it, and regenerate the lock.

For a combined installation:

- No override: use the shared template.
- One distinct override content: use it for the entire document, even if
  some selected profiles have no override.
- Identical override contents in several profiles: use that content.
- Different override contents: fail explicitly; make the overrides identical
  or remove them to use the shared template.

The shared template and all profile overrides have source paths and SHA-256
digests in lock schema 3. Adding, editing, or removing an override makes the
lock stale. Templates are verified before rendering; no unlocked fallback is
used. No template is copied into the target project.

Templates receive this context:

| Field | Value |
| --- | --- |
| `document_title` | `Agent Instructions` |
| `skillset_version` | Locked release version |
| `profiles` | Ordered dictionaries with `name`, `version`, `title`, and prepared `body` |
| `skills` | Ordered dictionaries with `name`, `description`, and a list of applicable `profiles` |
| `parallel_skills` | Boolean, disabled unless requested |

Render every `profile.body` verbatim exactly once. Render each `skill.name`
as a top-level H2 and its `skill.description` within that section. Keep a
single document-level H1. Include the `Skill Collaboration` H2 exactly when
`parallel_skills` is true, preserving the shared template's coordination and
fallback policy.

Rendering uses sandboxed Jinja2 with strict undefined variables and no HTML
autoescaping, because the output is Markdown. Template includes, imports,
and inheritance are unsupported. Missing context, invalid templates, or
output that violates the required structure fail before deployment writes.

### Merge, Overwrite, And Skill Installation

When writing, an existing `AGENTS.md` is a collision and exits with status `1`
unless `--merge` or `--overwrite` is supplied. These options are mutually
exclusive. Read-only `--dry-run` previews do not require either option, even
when the file already exists.

Use `--merge` to preserve existing instructions and append the rendered document
inside one managed block:

```bash
support/bin/skillset install profiles --name '^source-code$' --target "$TARGET/src" --merge
```

The block uses these reserved, standalone markers:

```text
<!-- BEGIN SKILLSET PROFILES -->
...rendered profiles and skill descriptions...
<!-- END SKILLSET PROFILES -->
```

Later merges replace only this block with the currently selected profiles and
collaboration settings; text before and after it stays unchanged. Profiles not
selected this time are removed from the block. Legacy profile blocks and other
content outside these markers remain untouched. Without an existing file,
`--merge` creates a document containing the same managed block. Missing,
duplicate, reversed, or non-standalone markers fail explicitly without writing.
Markers inside code examples or other comments are also rejected rather than
replaced. An existing file must be UTF-8; its permissions are preserved. The
rendered block keeps its own heading structure; existing headings are not
rewritten.

**Overwrite replaces the entire file, including
user-written instructions and profiles not selected by this invocation.**
No content or previous collaboration settings are inherited.

Old locks without `scriptCategories` must also be regenerated with
`support/bin/skillset lock`; regeneration preserves the existing release
version unless a bump or explicit version is requested.

The command also checks that the required skills are installed in
`<skills-target>/skills`. The skills target is `--skills-target`, else
`SKILLSET_TARGET_DIR`, else `~/.agents`. Missing skills produce a warning;
`--with-skills` installs them and keeps skills that are already installed:

```bash
support/bin/skillset install profiles --name '^test$' --target "$TARGET/tests" \
  --overwrite --with-skills --skills-target "$TARGET/.agents"
```

Use `--dry-run` to preview the profile and skill actions without writing.
The target must exist and must not be a symlink, and `AGENTS.md` must not be
a symlink. Template resolution, rendering, and validation also run during a
dry run. The preview reports selected profiles, template, deduplicated skills,
and collaboration mode.

Add `--content` to inspect the exact rendered document, or `--diff` to review
changes to an existing document without requiring `--overwrite`. Add `--merge`
to preview the complete merged file instead of a whole-file replacement.
With `--with-skills`,
the same file-level preview includes missing required skill bundles:

```bash
support/bin/skillset install profiles --name '^test$' --target "$TARGET/tests" \
  --with-skills --dry-run --content --diff
```

### Optional Skill Collaboration

`--parallel-skills` adds instructions for the consuming agent to create one
subagent per relevant skill when several skills apply to the task. Each worker
loads its skill and receives the shared objective, acceptance criteria,
context, and a bounded responsibility.

Workers share evidence and proposals, compare alternatives, and reconcile
disagreements. Where direct worker messaging is unavailable, the parent
relays findings and requests responses before integrating and validating the
solution. Independent work may run concurrently; dependent work and
conflicting edits must be coordinated. Workers must not recursively duplicate
skill roles.

If only one skill applies, normal single-role execution suffices. If subagents
are unavailable, the agent is instructed to disclose the limitation and
perform the skill roles sequentially. Unresolved disagreements must be
reported, not hidden behind a claim of consensus.

`--no-parallel-skills` explicitly disables this policy; disabled is the
default for every invocation, including overwrite. These switches only
control generated instructions. They do not launch agents or guarantee that
an external runtime supports delegation or messaging.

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
support/bin/skillset render plugins
```

GitLab CI and GitHub Actions run the same checks and keep the rendered
`skills/` as a job artifact for one week. GitHub Actions uses its validated
artifact for releases. Both run `markdownlint` as a non-blocking
job with the rules in `.markdownlint.yaml`. The Markdown sources currently have
246 findings in 15 of 29 files, so the job reports them and does not fail the
pipeline. To reproduce it locally, install `markdownlint-cli` and run:

```bash
markdownlint skills-src references-src profiles-src README.md .github
```

The repository keeps prompt sources for future migration, but converting them
to skills and supporting additional agent backends are outside the current
scope.

## Contributing

Change skills and reference files through the `/manage-skillset` workflow
described in [Maintaining The Skill Set](#maintaining-the-skill-set). Before
you open a merge request, run the complete validation suite from
[Development And Validation](#development-and-validation) and commit the
regenerated `skillset.lock` together with the source changes.
