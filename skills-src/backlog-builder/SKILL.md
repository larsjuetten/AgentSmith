---
name: backlog-builder
description: 'Build and maintain a product backlog of epics and user stories in a local ./backlog directory. Use when creating epics, writing user stories, grooming or refining a backlog, adding acceptance criteria, linking work to issue trackers (issue/ticket URLs), or tagging work by affected area (documentation, testing, operations, software-engineering, devops-engineering, ...). Assigns unique prefixed IDs (EPIC:/USER-STORY:), keeps an auditable append-only changelog with unique timestamps, and maintains an index in BACKLOG.md.'
metadata:
  version: "1.1.0"
  domain:
    - product-management
  categories:
    - git-commits
    - review-technical-documentation
    - write-markdown
  triggers: backlog creation, epic planning, user stories, acceptance criteria, backlog grooming, issue linkage, prioritization
  scope: backlog-implementation
  output-format: markdown-backlog-artifacts
  related-skills: requirement-engineer, tech-writer
argument-hint: 'Describe the epic, story, or backlog need to capture'
---

# Backlog Builder

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Git commit guidance](../../references/git-commits.md)
- [Technical documentation review guidance](../../references/review-technical-documentation.md)
- [Markdown writing guidance](../../references/write-markdown.md)

<!-- END MANAGED CATEGORY REFERENCES -->

Turn goals, feature ideas, and stakeholder needs into an auditable product
backlog of **epics** and **user stories**, persisted as Markdown in a local
`./backlog` directory with a single `BACKLOG.md` index.

## When to Use

- Creating a new epic or breaking one down into user stories
- Writing a user story with acceptance criteria
- Grooming / refining an existing backlog
- Tagging work by affected area or linking it to an issue tracker
- Reviewing backlog items for quality, traceability, or auditability

## Directory Layout

Everything lives under `./backlog` relative to the active project root. Each
user story is its own file; `BACKLOG.md` links every story to its parent epic:

```text
./backlog/
├── BACKLOG.md              # Index: all epics + links to their user stories
├── epics/
│   └── EPIC-<AREA>-<YYYYMMDD>.<N>-<slug>.md
└── stories/
    └── USER-STORY-<AREA>-<YYYYMMDD>.<N>-<slug>.md
```

`<slug>` is a short, descriptive, lowercase-hyphenated form of the item name
(e.g. `retention-policy-docs`), so filenames are self-explanatory at a glance.

Create the directory tree if it does not exist. If `BACKLOG.md` already exists,
read it first and append; never rewrite existing items in place.

## Core Rules (non-negotiable)

1. **Prefixed, unique, descriptive names.** Every item title begins with
   `EPIC:` or `USER-STORY:` followed by a short, unique, descriptive,
   human-readable name. Each user story lives in its **own file** and is linked
   from its parent epic in `BACKLOG.md`.
2. **Immutable, area-prefixed, timestamped IDs** (see [ID Scheme](#id-scheme)).
   The ID is the traceability anchor — never renumber, reuse, or delete it.
3. **Auditable.** Every item carries an append-only **Changelog** with unique
   timestamps. Never edit or remove past changelog entries; add a new one.
   Never delete an item — set its `Status` to `Deprecated` or `Removed`.
4. **Area tags.** Every epic and story is tagged with the area(s) it affects
   (see [Areas](#areas)) whenever an area can reasonably be assigned.
5. **Tracker links are generic.** Reference external issues via a neutral
   `Tracker` field holding one or more URLs. Do **not** name a concrete tool in
   prose or field names — a URL may point at any issue/ticket system.
6. **Source references are git-https links.** Links to documentation or code
   MUST be `https://` git-repository references (see
   [Referencing sources](#referencing-sources)), never local filesystem paths.
7. **Stories are descriptive and testable.** Every user story has a narrative
   description, links to relevant docs/code, and explicit acceptance criteria.

## ID Scheme

Format: `<TYPE>-<AREA>-<YYYYMMDD>.<N>`

- `<TYPE>` — `EPIC` or `USER-STORY`.
- `<AREA>` — uppercase area abbreviation (see table).
- `<YYYYMMDD>` — inception date. Get it with `date +%Y%m%d`; never change it.
- `.<N>` — 1-based index disambiguating items of the same type/area/date.

Examples: `EPIC-DOC-20260724.1`, `USER-STORY-TEST-20260724.1`,
`USER-STORY-DEVOPS-20260724.2`.

The filename is the ID followed by a descriptive `-<slug>` (e.g.
`USER-STORY-TEST-20260724.1-flaky-suite-quarantine.md`). The item title inside
the file is `EPIC: <name>` or `USER-STORY: <name>`.

## Areas

| Abbrev | Area |
|--------|------|
| `DOC` | documentation |
| `TEST` | testing |
| `OPS` | operations |
| `SWE` | software-engineering |
| `DEVOPS` | devops-engineering |
| `SEC` | security |
| `DATA` | data |
| `UX` | user-experience |
| `INFRA` | infrastructure |

Add new areas when none fit; keep the abbreviation short and uppercase, and
record it in the `BACKLOG.md` legend.

## Changelog & Auditability

Each item file ends with a `## Changelog` section. Every meaningful change
appends one row with a **unique** ISO-8601 timestamp:

```text
- 2026-07-24T14:32:07+02:00 — Created. (author)
- 2026-07-24T15:10:41+02:00 — Added acceptance criteria AC-3. (author)
```

- Get the timestamp with `date +%Y-%m-%dT%H:%M:%S%z`. If two edits would share a
  second, bump by one second so every entry is unique.
- Entries are append-only: correct mistakes with a new entry, never by editing
  or deleting an old one.
- `author` is the git user (`git config user.name`) or `agent` when unknown.

## Referencing Sources

Point at a **git repository over https**, never a working-copy path:

```text
[<repo-relative-path>](<repo-web-url>/-/blob/<ref>/<path>)
```

- Derive `<repo-web-url>` from the remote
  (`git -C <dir> remote get-url origin`), converting SSH to https
  (`git@host:group/project.git` → `https://host/group/project`).
- Use `/-/blob/` for GitLab-style hosts, `/blob/` for GitHub-style.
- Pin `<ref>` to a commit SHA or tag for done/verified items; a branch (e.g.
  `main`) MAY be used for living references. Append `#L42` / `#L42-L60` for a
  specific location.

## Procedure

1. **Locate/create `./backlog`.** Read `BACKLOG.md` and existing items to reuse
   areas, avoid duplicate names, and find the next free `.<N>` index.
2. **Classify** the request as an epic (large, spans multiple stories) or a
   user story (single, deliverable, testable increment).
3. **Assign an ID** using the [ID Scheme](#id-scheme) and today's date.
4. **Draft the item** from the matching template below; run the
   [quality checklist](#quality-checklist).
5. **Write the item file** under `epics/` or `stories/`.
6. **Update `BACKLOG.md`**: add/refresh the epic row and the nested links to its
   user stories. Keep stories grouped under their parent epic.
7. **Record the changelog entry** in the item file with a unique timestamp.
8. **Report** the IDs created/changed and flag anything still needing input.

## Epic Template

```markdown
# EPIC: <short unique name>

- **ID:** EPIC-<AREA>-<YYYYMMDD>.<N>
- **Status:** Proposed | Active | Blocked | Done | Deprecated | Removed
- **Areas:** documentation, devops-engineering
- **Tracker:** <https://.../issue-url>  <!-- optional, one or more -->
- **Owner:** <name or team>

## Goal

<Outcome-focused statement of what this epic achieves and why it matters.>

## Scope

<In scope / out of scope, key constraints.>

## User Stories

- USER-STORY-<AREA>-<YYYYMMDD>.<N> — <name> — [link](../stories/USER-STORY-<AREA>-<YYYYMMDD>.<N>-<slug>.md)

## Changelog

- <ISO-8601 timestamp> — Created. (author)
```

## User Story Template

```markdown
# USER-STORY: <short unique name>

- **ID:** USER-STORY-<AREA>-<YYYYMMDD>.<N>
- **Epic:** EPIC-<AREA>-<YYYYMMDD>.<N> — [link](../epics/EPIC-<AREA>-<YYYYMMDD>.<N>-<slug>.md)
- **Status:** Proposed | Ready | In-Progress | Blocked | Done | Deprecated | Removed
- **Areas:** testing
- **Tracker:** <https://.../issue-url>  <!-- optional, one or more -->

## Story

As a **<role>**, I want **<capability>**, so that **<benefit>**.

## Description

<Descriptive narrative with context. Include git-https references to relevant
documentation or code, e.g.
[docs/REQS.md](https://host/group/project/-/blob/main/docs/REQS.md).>

## Acceptance Criteria

- AC-1: <Given/When/Then or a testable, observable condition.>
- AC-2: <...>

## Changelog

- <ISO-8601 timestamp> — Created. (author)
```

## BACKLOG.md Template

```markdown
# Backlog

Index of all epics and their user stories.

## Legend

- **Areas:** DOC=documentation, TEST=testing, OPS=operations,
  SWE=software-engineering, DEVOPS=devops-engineering, SEC=security,
  DATA=data, UX=user-experience, INFRA=infrastructure.
- IDs are immutable. Items are never deleted — see each item's Status/Changelog.

## Epics

### EPIC-<AREA>-<YYYYMMDD>.<N> — <name> — `<Status>`

[Epic](./epics/EPIC-<AREA>-<YYYYMMDD>.<N>-<slug>.md) · Areas: documentation

- [USER-STORY-<AREA>-<YYYYMMDD>.<N> — <name>](./stories/USER-STORY-<AREA>-<YYYYMMDD>.<N>-<slug>.md) — `<Status>`
```

## Quality Checklist

Before saving, verify each item:

- [ ] Title prefixed with `EPIC:` or `USER-STORY:`, unique, and descriptive.
- [ ] Each user story is a separate file linked from its epic in `BACKLOG.md`.
- [ ] Filename is the ID plus a descriptive slug, and the ID is not reused.
- [ ] Tagged with at least one area (unless genuinely none applies).
- [ ] `Tracker` links, if present, are generic URLs (no tool named in prose).
- [ ] All doc/code references are git-https links, not local paths.
- [ ] User story has a narrative description and ≥1 acceptance criterion.
- [ ] Acceptance criteria are observable/testable, not vague.
- [ ] Changelog has an entry with a unique ISO-8601 timestamp.
- [ ] `BACKLOG.md` updated with the epic and links to its stories.
```
