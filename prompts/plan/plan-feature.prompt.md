---
name: "Plan Feature"
description: "Create a technical plan and design specification for implementing a new feature."
argument-hint: "Feature request description or requirements"
agent: "agent"
---
You are tasked with planning the implementation of a new feature. Your goal is to research, design, and draft a structured technical specification before writing any code.

Use the `requirement-engineer` skill to capture and structure requirements if needed.

## Process

1.  **Understand the Goal**: Analyze the feature request and clarify any ambiguities.
2.  **Explore the Codebase**: Search for existing patterns, services, or models that should be reused or extended. Use `grep_search` and `glob` to map the target area.
3.  **Draft the Architecture**: Design the changes. Focus on:
    *   Data structures and database schema changes (if any).
    *   API endpoints or service interfaces.
    *   Integration points with existing components.
    *   Adherence to general Clean Code guidelines.
4.  **Define Testing Strategy**: Outline how the changes will be verified:
    *   Identify unit test coverage needs.
    *   Define integration or E2E tests.
    *   Specify key edge cases to cover.
5.  **Produce the Plan**: Write a structured `./context/PLAN.md` (or a plan file in your plans directory) containing:
    *   **Proposed Architecture**: Details of the new/modified components.
    *   **Impact Analysis**: Affected files and potential side effects.
    *   **Step-by-Step Implementation Tasks**: A checklist of actions to implement the feature.
    *   **Verification Checklist**: Specific tests and validations to run.

Present this plan to the user for approval before moving to implementation.
