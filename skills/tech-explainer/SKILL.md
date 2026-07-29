---
name: tech-explainer
description: "Explain complex technical relationships, architectures, and systems in clear, perceivable prose. Use when: explaining how components relate, writing architecture overviews, making abstract systems concrete, translating code structure into concepts, documenting data flows, clarifying causality chains, writing for mixed-experience audiences."
metadata:
  version: "1.0.0"
  domain: documentation
  triggers: architecture explanation, system design communication, data flow documentation, technical writing, concept translation
  scope: technical-documentation
  output-format: explanatory-markdown
  related-skills: requirement-engineer, code-reviewer, cloud-architect
argument-hint: "What to explain, and optionally: target audience and depth (overview/deep-dive)"
---

# Tech Explainer

## Purpose

Transform complex technical structures — component relationships, data flows, state machines, dependency graphs, system architectures — into explanations that land immediately.

**Target audience:** Technical readers who are not yet experts. They understand basic concepts (what a pod is, what a controller does) but do not yet hold a full mental model of how the system hangs together. They need the *why* and the *how*, not just the *what*.

**Output medium:** Markdown documents (architecture docs, ADRs, READMEs, inline doc comments).

The goal is **perceptual clarity**: the reader builds a correct mental model on the first pass, without needing to ask a follow-up question.

## Procedure

### 1. Anchor Before You Explain

Assume the reader knows the basics but not the internals. Start from a concept they already hold. Never open with new vocabulary.

> Bad: "The GenericReconciler uses a level-triggered controller-runtime loop to manage finalizer lifecycle."
> Good: "Think of the reconciler as a watchdog: it wakes up whenever something changes, checks if reality matches the desired state, and acts to fix any gap. The GenericReconciler is T-CO's standard implementation of this pattern."

Calibration rule: if a concept requires more than one sentence to define, introduce it as a named section, not inline.

### 2. Name the Parts, Then Relate Them

Define all terms exactly once before using them. Introduce a component by: **name → role → what it owns**.

```
AddonDefinition  — declares what an addon IS (releases, inputs, dependencies)
AddonDeployment  — says WHERE and WITH WHAT to run it
AddonInstance    — records what IS actually running
```

### 3. Show Concrete Before Abstract

Give one real example first. Abstract generalizations come after.

> First: "When calico fails to reach the workload API server, Flux sets ReconciliationFailed on the Kustomization."
> Then: "In general, Flux conditions on managed resources surface connectivity failures as Warning events."

### 4. Express Causality, Not Just Facts

Use "X because Y" and "X causes Y" over lists of isolated facts.

> Weak: "The workload cluster has EOF errors. Flux kustomizations are failing."
> Strong: "Flux cannot reach the workload API at `172.17.0.4:6443` (EOF). Because Flux does a dry-run against the live API before applying, every Kustomization that targets the workload cluster is now failing."

### 5. Use Progressive Disclosure

Layer depth: orientation → mechanism → detail → edge cases. For a non-expert technical audience, do **not** skip the mechanism layer — that is where understanding actually forms.

| Layer | Answers | Typical length | Non-expert note |
|-------|---------|----------------|----------------|
| Orientation | What is this? What role does it play? | 1–2 sentences | Use an analogy |
| Mechanism | How does it work? What triggers it? | 1 short paragraph | Explain causality, not just sequence |
| Detail | What are the key fields / steps / states? | Structured list or table | Define every term in the list |
| Edge cases | What can go wrong? What are the limits? | Bullets | State what the symptom looks like, not just that it can happen |

Only go as deep as the question requires. Signal transitions with headings.

### 6. Map Relationships Visually

Use Mermaid for graphs and flows. Use tables for comparisons.

**For ownership / dependency hierarchies:**
```mermaid
graph TD
  A[AddonDeployment] -->|creates| B[AddonInstance]
  B -->|references| C[AddonDefinition]
  B -->|targets| D[TCaasCluster]
```

**For comparisons:** Side-by-side tables beat prose for "X vs Y" questions.

**For data flows:** `sequenceDiagram` or `flowchart LR` beats bullet lists.

### 7. Close With "So What"

End every explanation with the practical implication.

> "This means you can upgrade an addon independently of the cluster's Bundle version — no bundle bump required."


### 8. Use References Liberally

Use links to code, docs, and other explanations. Avoid assuming the reader knows where to look.
When referencing something that lives outside the current git repository, provide a full URL. When referencing something that lives inside the current git repository, provide a relative path.
Use inline links for terms that are defined elsewhere. Use footnotes for longer references.
Markdown headings are your friend: break long explanations into sections, and link to them from the top.

### 9. Table of Contents

The first main heading should be a table of contents. Use the `[[TOC]]` syntax to generate it automatically.


## Decision Guide: Which Format to Choose

| Situation | Best format |
|-----------|-------------|
| How two systems interact | Sequence diagram + 1-para narrative |
| Three or more interacting components | Graph diagram + roles table |
| Causes of an error | Causality chain prose ("A → B → C because...") |
| Comparing two options | Comparison table + recommendation sentence |
| Step-by-step process | Numbered list with "why" annotations |
| State machine | State diagram + transitions table |
| Hierarchy (owners, parents) | Indented tree or ownership diagram |

## Quality Checks

Before finishing an explanation, verify:

- [ ] No term used before it's defined
- [ ] At least one concrete example before any abstract statement
- [ ] Each relationship expressed as causality, not coincidence
- [ ] Visual aid included if ≥3 components interact
- [ ] Final sentence states the practical implication
- [ ] No unnecessary hedging ("it might possibly be that...")
- [ ] No padding ("As you can see from the above...")
- [ ] Mechanism layer present — reader can answer "why does this happen?" after reading
- [ ] No assumed expert knowledge: every acronym expanded on first use, every internal term linked or defined
- [ ] Follow the markdown style guide: headings, tables, code blocks, and lists used consistently and according to markdown lint rules https://github.com/markdownlint/markdownlint/blob/main/docs/RULES.md
- [ ] Follow the mermaid style guide: https://mermaid.js.org/syntax/flowchart.html
- [ ] All references are valid and up to date (no dead links, no references to removed code)

## Anti-patterns to Avoid

| Anti-pattern | Fix |
|-------------|-----|
| Acronym storm | Spell out on first use, define in a table |
| Wall of bullets | Group bullets under a mechanism paragraph |
| "It's complicated" | Break into layers, tackle one layer at a time |
| Symmetric description | Emphasize the asymmetry — which side drives, which follows |
| Abstract-first | Always lead with the concrete case |
