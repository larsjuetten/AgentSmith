---
name: tech-writer
description: "Explain and review complex technical relationships, architectures, and systems in clear, perceivable prose. Supports write and review flows with explicit naming, wording, and diagram-to-text consistency checks."
metadata:
  version: "1.2.1"
  domain:
    - technical-documentation
  reference-categories:
    - code-reviews
    - git-commits
    - review-merge-requests
    - review-technical-documentation
    - write-markdown
  triggers: architecture explanation, system design communication, data flow documentation, technical writing, concept translation, documentation review, consistency review
  scope: technical-documentation
  output-format: explanatory-markdown
  related-skills: requirement-engineer, software-engineer, cloud-architect
argument-hint: "Describe what to write or review, and optionally: target audience and depth (overview/deep-dive)"
---

# Tech Writer

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Code review guidance](references/)
- [Git commit guidance](references/)
- [Merge request review guidance](references/)
- [Technical documentation review guidance](references/)
- [Markdown writing guidance](references/)

<!-- END MANAGED CATEGORY REFERENCES -->

## Table Of Contents

Create a Markdown table of contents near the top of the document with links to the
major sections so navigation stays stable as sections evolve.

Follow these rules for the table of contents:

- The TOC shall appear before the first H2 section.
- The table of contents shall not include the H1 heading.
- There shall not be an additional section for Table of Contents, which is then
  again referenced in the TOC.

```markdown
# Architecture Overview

Brief introductory context explaining system goals.

- [Purpose](#purpose)
- [Mode Selection](#mode-selection)
- [Writing Style](#writing-style)
- [Shared Consistency Framework](#shared-consistency-framework)
- [Write Flow](#write-flow)
- [Review Flow](#review-flow)

## Purpose
```

## Purpose

Transform complex technical structures into explanations that build a correct
mental model on the first pass. This skill supports two modes:

- Write mode: create new technical explanations.
- Review mode: detect and report inconsistencies in existing explanations.

Both modes must enforce consistency across naming, wording, and any referenced
diagram artifacts.

## Mode Selection

Choose the mode from user intent:

- Use write mode when the user asks to create or improve technical content.
- Use review mode when the user asks to assess quality, consistency, or gaps.

If intent is ambiguous, ask one short question to confirm mode before writing.

## Writing Style

Target a technical audience by default. Prose must be exact and concise:

- Do not be chatty; avoid conversational filler, pleasantries, and
  meta-commentary.
- Focus on precise mechanics, concrete causality, and essential technical
  context.
- Keep statements verifiable, unambiguous, and information-dense.

This is the default writing style. However, this style can be changed when
prompted to use a different writing style.

## Shared Consistency Framework

Apply these checks in both write and review flows.

### Naming Consistency

- Use one canonical name per concept.
- Define aliases once in a term map, then use canonical names in prose.
- Expand acronyms on first use.
- Ensure section titles, tables, and diagram labels use the same term set.

### Wording Consistency

- Describe the same behavior with stable wording across sections.
- Keep direction terms consistent (source/target, parent/child, producer/consumer).
- Ensure summary claims do not contradict mechanism and detail sections.

### Diagram And Description Consistency

- Each key entity in text must appear in at least one referenced diagram or be
  explicitly marked as non-visualized.
- Each critical relation in diagrams must be explained in prose.
- Directionality must align between arrows/messages and causal text.
- States and transitions must use matching names in diagrams and prose.

## Map Relationships Visually

Use diagrams when they reduce ambiguity, not as decoration.

- Use sequence diagrams for cross-component interactions.
- Use flowcharts for control and decision paths.
- Use state diagrams when state transitions matter to behavior.
- Pair each diagram with a short prose interpretation.

Example ownership map:

```mermaid
graph TD
  A[AddonDeployment] -->|creates| B[AddonInstance]
  B -->|references| C[AddonDefinition]
  B -->|targets| D[TCaasCluster]
```

## Use References Liberally

Always link claims to evidence so readers can verify context quickly.

- Use repository-relative links for content inside the same repository.
- Use full URLs for content outside the repository.
- Link first mention of internal terms to their source definition.
- Prefer inline links for short references and footnotes for long references.

## Diagram Coverage Rules

Use format-aware checks for referenced diagrams.

### Mermaid And PlantUML

- Check label parity between diagram nodes/participants and text glossary.
- Check edge/message verbs against prose causality statements.

### drawio And Excalidraw

- Require a short legend or label inventory in the text.
- Validate that legend labels and prose terms are aligned.

### Generic Image Diagrams (png, svg, jpg)

- Require a caption with purpose and scope.
- Require a text mapping section that lists entities and relations visible in the image.

## Write Flow

### 1. Build Context

- Identify audience and target depth. If not told otherwise the audience is software and devops engineers.
- Gather source material and referenced diagrams.

### 2. Define Canonical Terms

- Create a glossary with canonical names, aliases, and acronym expansions.

### 3. Draft With Progressive Disclosure

Structure content as:

1. Orientation
2. Mechanism
3. Details
4. Edge cases
5. Practical implication

Lead with one concrete example before abstract generalization.

### 4. Add Visual Mapping

- Add or reference diagrams where three or more components interact.
- Add explicit text mapping from prose terms to diagram labels.

### 5. Run Shared Consistency Checks

- Validate naming, wording, and diagram consistency before finalizing.

### Write Output Contract

The output must contain:

1. Audience and scope
2. Glossary (canonical terms plus aliases)
3. Explanation body (orientation/mechanism/details/edge cases)
4. Diagram references and mapping notes
5. Practical implication
6. Consistency checklist result

## Review Flow

### 1. Extract Claims And Terms

- Parse key claims, entities, states, and relationships from the text.
- Build a working term map from prose and diagrams.

### 2. Detect Inconsistencies

- Find naming drift, conflicting wording, and diagram-text mismatches.
- Classify findings by severity:
  - Blocking: contradiction that changes meaning.
  - Major: missing or conflicting critical entity/relation/state.
  - Minor: wording drift with no semantic break.
  - Enhancement: clarity improvement.

### 3. Produce Inconsistency Overview

Provide a concise overview table first, then detailed findings.

Each inconsistency must include:

1. What is inconsistent.
2. Why it is inconsistent.
3. Impact if unresolved.
4. At least one concrete suggestion to resolve it.

If immediate resolution is not feasible, suggest explicit follow-up wording that
can be added to the text.

### 4. Prompt User For Resolution Path

For each blocking or major finding, ask the user to choose one resolution path:

1. Apply suggested correction now.
2. Keep current wording and add explicit follow-up text.
3. Defer with a tracked follow-up note.

### Review Output Contract

The output must contain:

1. Inconsistency overview
2. Severity-ranked findings
3. Explanation plus suggestions for each finding
4. Follow-up recommendation when unresolved
5. Final status: ready, conditional, or blocked

Policy: any blocking or major inconsistency sets status to blocked unless it is
resolved or explicitly documented with follow-up text.

## Decision Guide

| Situation | Best format |
|-----------|-------------|
| How two systems interact | Sequence diagram and one-paragraph narrative |
| Three or more interacting components | Graph diagram and roles table |
| Causes of an error | Causality chain prose |
| Comparing two options | Comparison table and recommendation sentence |
| Step-by-step process | Numbered list with why notes |
| State machine | State diagram and transitions table |
| Hierarchy (owners, parents) | Indented tree or ownership diagram |

## Quality Checklist

- [ ] No term is used before definition.
- [ ] At least one concrete example appears before abstraction.
- [ ] Relationships are expressed as causality, not coincidence.
- [ ] Visual aid is present when three or more components interact.
- [ ] Practical implication is explicit.
- [ ] Acronyms are expanded on first use.
- [ ] Referenced diagrams and prose are aligned.
- [ ] Table of contents appears before the first H2 section, excludes the H1
  heading, and does not reference a Table of Contents section.
- [ ] Blocking and major inconsistencies are resolved or explicitly tracked.
- [ ] Markdown formatting follows markdownlint conventions.
- [ ] References are valid and current.
