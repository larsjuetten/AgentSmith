---
description: "Language-neutral code smells for writing and reviewing code."
applyTo: "**"
categories:
  - code-reviews
  - coding-clean-code
---
# Code Smells

Code smells are recurring patterns that can make code harder to understand,
change, test, or operate. A smell is a reason to investigate, not proof of a
defect. Consider the code's purpose, constraints, and surrounding design before
recommending a change.

## Design and Structure

- **God object or module**: One type or module owns unrelated responsibilities
  and accumulates many reasons to change.
- **Long function or mixed abstraction levels**: A function handles several
  distinct tasks or mixes high-level decisions with low-level details, making
  its behavior difficult to follow.
- **Duplicated logic**: The same business rule is implemented in multiple
  places and can drift as requirements change. Similar-looking code is not
  necessarily duplication if the rules differ.
- **Divergent change**: One module is repeatedly changed for unrelated reasons.
- **Shotgun surgery**: A single behavior change requires edits across many
  unrelated modules because responsibility is scattered.
- **Speculative generality**: Abstractions, extension points, or options exist
  without a current requirement or a demonstrated need.
- **Dead or unreachable code**: Code, branches, configuration, or parameters
  that are no longer used obscure the supported behavior.
- **Leaky abstraction**: Callers must know implementation details that an
  interface or module should hide.

## Naming and Data

- **Unclear or misleading names**: Names obscure intent, use unexplained
  abbreviations, or promise behavior the code does not provide.
- **Magic values**: Unexplained literals or strings encode domain rules,
  configuration, or protocol values that should have a meaningful name or
  centralized definition.
- **Primitive obsession**: Related or domain-specific values are represented
  as unrelated primitives, making invalid combinations easy to create.
- **Data clumps**: The same group of values repeatedly travels together but is
  not represented or handled as a cohesive concept where that would clarify
  the model.
- **Long parameter lists or flag arguments**: Calls are difficult to
  understand, or boolean flags make one function represent several distinct
  behaviors.
- **Sentinel and nullable-value misuse**: Special values such as `null`, `-1`,
  or an empty string ambiguously mean both valid data and missing or failed
  results.

## Control Flow and Behavior

- **Excessive nesting or complex conditionals**: Deeply nested branches or
  compound conditions hide important cases and make paths difficult to verify.
- **Type or state dispatch scattered across the code**: Repeated conditionals
  inspect the same type or state in many places, risking inconsistent behavior.
- **Hidden side effects**: A function changes shared state, performs I/O, or
  triggers other work that its name or interface does not make apparent.
- **Temporal coupling**: Correctness depends on callers invoking operations in
  a particular order that is not represented or enforced by the interface.
- **Swallowed or obscured errors**: Errors are ignored, broadly caught without
  meaningful handling, or converted into success-shaped defaults that hide
  failure from callers.
- **Repeated or inconsistent error handling**: Similar operations apply
  different policies for reporting, propagating, or recovering from errors.

## Dependencies and Boundaries

- **Tight coupling or inappropriate intimacy**: A component relies on another
  component's internal details or reaches through several layers to do its
  work.
- **Feature envy**: A function repeatedly uses another component's data and
  behavior more than its own, suggesting misplaced responsibility.
- **Cyclic dependencies**: Components depend on each other in a cycle, making
  them harder to understand, test, or change independently.
- **Hardcoded dependencies**: Concrete services, paths, or environment-specific
  values are embedded where the design requires configuration or a
  substitutable dependency.

## Comments and Tests

- **Redundant or stale comments**: Comments repeat the code without adding
  context, or no longer describe what the code does.
- **Tests coupled to implementation details**: Tests break after harmless
  internal changes instead of checking observable behavior.
- **Brittle tests**: Tests depend on timing, shared state, execution order, or
  external systems in ways that make results unreliable.
- **Unclear test intent**: Test names, setup, or assertions make it difficult
  to tell which behavior and outcome are being verified.

## Performance and Resource Use

- **Inefficient repeated work**: Work is repeated unnecessarily, such as
  repeated queries or conversions inside a loop, with a measurable impact or
  clear scaling risk.
- **Unbounded resource use**: Memory, connections, file handles, or other
  resources can accumulate or remain open longer than intended.
- **Premature optimization**: Complexity is added for a performance benefit
  that has not been demonstrated and that makes the code harder to maintain.

## Using This List in Code Reviews

- Identify the specific code and explain the maintenance, correctness,
  reliability, security, or performance risk it creates.
- Consider whether the pattern is intentional, required by a constraint, or
  already mitigated elsewhere.
- Recommend a concrete improvement proportional to the demonstrated impact.
- Distinguish defects and risks from optional style preferences; do not request
  a refactor solely because a pattern appears on this list.
