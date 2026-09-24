---
name: requirement-engineer
description: 'Elicit, write, and maintain verifiable software requirements in REQS.md. Use when capturing requirements, writing specs, defining acceptance criteria, reviewing requirement quality, or translating stakeholder needs into testable statements. Assigns area-prefixed, timestamped IDs (SEC, PERF, OPS, FUNC, ...) and enforces RFC 2119 keywords (MUST, SHOULD, MUST NOT).'
metadata:
  version: "1.1.0"
  domain:
    - product-management
  categories:
    - code-reviews
    - git-commits
    - write-markdown
  triggers: requirements engineering, specification writing, acceptance criteria, RFC 2119, requirement validation, traceability
  scope: requirements-engineering
  output-format: requirements-specification
  related-skills: backlog-builder, test-engineer, tech-writer
argument-hint: 'Describe the feature, system, or need to capture requirements for'
---

# Requirement Engineer

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Code review guidance](../../references/code-reviews.md)
- [Git commit guidance](../../references/git-commits.md)
- [Markdown writing guidance](../../references/write-markdown.md)

<!-- END MANAGED CATEGORY REFERENCES -->

Capture stakeholder needs as clear, atomic, verifiable requirements and persist
them in a `REQS.md` file using a consistent, traceable ID scheme.

## When to Use

- Turning a feature request, idea, or stakeholder conversation into requirements
- Writing or refining a specification
- Adding requirements to an existing `REQS.md`
- Reviewing requirements for quality (atomicity, verifiability, ambiguity)
- Defining acceptance criteria for a story or epic

## Core Rules (non-negotiable)

1. **One requirement = one statement.** Atomic. No "and"/"or" that hides two needs.
2. **RFC 2119 keywords only** for obligation level, uppercased:
   - `MUST` / `MUST NOT` / `REQUIRED` — mandatory.
   - `SHOULD` / `SHOULD NOT` / `RECOMMENDED` — strong preference; deviation needs justification.
   - `MAY` / `OPTIONAL` — truly discretionary.
3. **Every requirement is verifiable.** It must state a condition you can test,
   measure, inspect, or demonstrate. If you cannot describe how to prove it, rewrite it.
4. **Every requirement has a unique, area-prefixed, timestamped ID** (see below).
5. **Solution-free.** State *what* is needed and *why*, not *how* to implement it,
   unless the "how" is itself the constraint.
6. **Measurable, not vague.** Ban words like "fast", "user-friendly", "robust",
   "efficient" without a number, threshold, or observable criterion.
7. **Reference by git repository, not local path.** Every `Source` and
   `Verified-by` pointer to code, config, tests, or docs MUST be a git-repo
   reference (see [Referencing sources and evidence](#referencing-sources-and-evidence)).
   Never use absolute filesystem paths or relative paths that traverse outside
   the requirements document's own repository.

## ID Scheme

Format: `AREA-YYYYMMDD.N`

- `AREA` — capitalized abbreviation of the requirement's area (see table).
- `YYYYMMDD` — the date the requirement was first created (inception timestamp). Never change it.
- `.N` — 1-based index disambiguating requirements created on the same date in the same area (`.1`, `.2`, ...).

Examples: `SEC-20260724.1`, `PERF-20260724.1`, `PERF-20260724.2`, `FUNC-20260725.1`.

**Rules:**
- The ID is immutable once assigned — it is the traceability anchor. Never renumber or reuse an ID.
- If a requirement is dropped, mark its status `Deprecated` or `Removed`; do **not** delete the line or recycle the ID.
- To supersede a requirement, create a new ID and reference the old one in `Supersedes`.
- Get the current date with `date +%Y%m%d` rather than guessing.

### Standard Areas

| Prefix | Area | Covers |
|--------|------|--------|
| `FUNC` | Functionality | Behavior, features, business rules |
| `PERF` | Performance | Latency, throughput, capacity, scalability |
| `SEC`  | Security | AuthN/Z, encryption, secrets, threat mitigations |
| `OPS`  | Operations | Deployment, monitoring, logging, backup, upgrades |
| `REL`  | Reliability | Availability, fault tolerance, recovery (RTO/RPO) |
| `USA`  | Usability | UX, accessibility, i18n |
| `DATA` | Data | Retention, integrity, migration, privacy/GDPR |
| `COMP` | Compliance | Legal, regulatory, standards, audit |
| `MAINT`| Maintainability | Code quality, modularity, documentation |
| `PORT` | Portability | Platform, environment, infrastructure independence |
| `IFACE`| Interface | APIs, protocols, integration contracts |
| `CONS` | Constraint | Fixed technology, budget, timeline, external limits |

Add new areas when none fit; keep prefixes short, uppercase, and documented in the file's legend.

## Referencing Sources and Evidence

Requirements must stay traceable even when the code they describe lives in a
different repository than `REQS.md`. Always point at a **git repository**, never
at a local working-copy path.

**Format** — a Markdown link whose text is the repo-relative path and whose
target is the file on the hosting platform:

```text
[<project>/<path>](<repo-web-url>/-/blob/<ref>/<path>)
```

- `<repo-web-url>` — the project's web URL (derive it from the remote, e.g.
  `git@host:group/project.git` → `https://host/group/project`).
- `-/blob/` is the GitLab path segment; use `/blob/` for GitHub-style hosts.
- `<ref>` — pin the reference according to the requirement's maturity:
  - Use a **commit SHA or tag** when `Status: Verified`, so the evidence is
    immutable.
  - A **branch** (e.g. `main`) MAY be used for living source references that are
    expected to evolve.
- Append a line anchor (`#L42` / `#L42-L60`) when a specific location matters.

**Same-repository references** (the file lives in the same repo as `REQS.md`)
MAY use a repository-root-relative path (e.g. `adrs/0011-....md`). **Cross-repository**
references MUST use the full repo-URL form above.

Get the remote for a working copy with `git -C <dir> remote get-url origin`
rather than guessing the URL.

## Procedure

1. **Determine the target `REQS.md`.** Prefer a `docs/` or `requirements/` subfolder
   of the active project (e.g. `docs/REQS.md`). If one already exists, append to it.
2. **Read any existing `REQS.md`** to reuse areas, avoid duplicates, and find the
   next free `.N` index for today's date in each area.
3. **Elicit / clarify** the need. For each candidate requirement, confirm:
   - The actor/stakeholder and the goal.
   - The obligation level (MUST vs SHOULD vs MAY).
   - A concrete, measurable acceptance condition.
4. **Draft each requirement** using the entry template below. Run the
   [quality checklist](#quality-checklist) on every one.
5. **Assign IDs**: pick the area prefix, today's date, and the next index.
6. **Write to `REQS.md`.** Create the file with the standard header if new;
   otherwise append under the correct area section.
7. **Report** the IDs created and flag any requirement that still needs a
   stakeholder decision (leave `Status: Proposed`).

## Requirement Entry Template

```markdown
### FUNC-20260724.1 — Short title

**Statement:** The system MUST <observable behavior / constraint with measurable criteria>.

- **Rationale:** Why this is needed (stakeholder value / risk mitigated).
- **Verification:** Test | Demonstration | Inspection | Analysis — how it is proven.
- **Verified-by:** (optional) git-repo reference(s) to the test, commit, or evidence that satisfy this requirement.
- **Priority:** MUST | SHOULD | MAY
- **Status:** Proposed | Accepted | Implemented | Verified | Deprecated
- **Source:** Stakeholder / document / git-repo reference.
- **Supersedes:** (optional) prior requirement ID.
```

Keep `Statement` to a single sentence. Put elaboration in the sub-fields.
`Verification` states *how* it will be proven; `Verified-by` records the concrete
evidence once it exists, given as a
[git-repo reference](#referencing-sources-and-evidence) — for example
`[perf/latency_test.go](https://gitlab.example.com/group/proj/-/blob/a1b2c3d/perf/latency_test.go#L20)`.
Set `Status: Verified` only when `Verified-by` points to passing evidence.

## REQS.md File Skeleton

Use this when creating a new file:

```markdown
# Requirements

Requirements follow RFC 2119 keywords (MUST, SHOULD, MAY). IDs are immutable:
`AREA-YYYYMMDD.N`.

## Legend

| Prefix | Area |
|--------|------|
| FUNC | Functionality |
| PERF | Performance |
| SEC  | Security |
| OPS  | Operations |
<!-- add areas as used -->

## Functionality (FUNC)

<!-- FUNC requirements -->

## Performance (PERF)

<!-- PERF requirements -->
```

## Quality Checklist

Reject or rewrite any requirement that fails a check:

- [ ] **Atomic** — exactly one testable need.
- [ ] **Verifiable** — a clear method exists to prove it (test/demo/inspect/analyze).
- [ ] **Unambiguous** — no "fast", "easy", "etc.", "as appropriate"; thresholds are numeric.
- [ ] **RFC 2119 keyword** present and uppercased.
- [ ] **Solution-free** — describes need, not implementation (unless it is a `CONS`).
- [ ] **Consistent** — does not contradict another requirement.
- [ ] **Traceable** — has a unique immutable ID and a `Source`; every code/doc pointer is a git-repo reference, not a local path.
- [ ] **Feasible** — achievable within known constraints.
- [ ] **Necessary** — traces to a real stakeholder need, not gold-plating.

## Anti-patterns

- Compound requirements joined by "and"/"or" → split them.
- "The system should be secure/fast/reliable" → no measurable criterion.
- Deleting or renumbering an ID → breaks traceability; deprecate instead.
- Prescribing a specific library/algorithm inside a functional requirement.
- Passive, actor-less statements ("errors are handled") → name who does what, observably.
- Local filesystem or relative paths as evidence (`../../repo/file.yaml`) → use a git-repo reference instead.
