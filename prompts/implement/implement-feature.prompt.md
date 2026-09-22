---
name: "Implement Feature"
description: "Surgically implement a feature based on an approved technical plan."
argument-hint: "Path to the approved plan file"
agent: "agent"
---
You are tasked with implementing a feature based on the approved technical plan provided in: {{argument}}

Your goal is to apply surgical, high-quality code changes that fulfill the plan's requirements while adhering strictly to our coding guidelines.

## Process

1.  **Read the Plan**: Analyze the implementation steps and verification list.
2.  **Verify Existing State**: Check the files to be modified and ensure there are no unexpected conflicts.
3.  **Implement Step-by-Step**:
    *   Apply changes one task at a time.
    *   Adhere to our language-specific guidelines: see the **python**, **shell**, or **golang** language instructions.
    *   Write clean, self-documenting code following the **clean-code** instructions. Do not introduce speculative or "just-in-case" logic.
    *   Ensure that each change is small, atomic, and testable.
    *   Use `software-engineer` and the relevant language instructions to write idiomatic code. Use `cli-developer` for command-line interface work.

4.  **Run Ecosystem Formatters/Linters**:
    *   Before concluding, check if tools like `black`, `eslint`, or `prettier` are available and run them.
5.  **Add/Update Tests**:
    *   Implement the tests defined in your verification strategy. Use the `test-engineer` skill to ensure high-quality test coverage.
6.  **Validate**: Run the test suite to confirm correctness and ensure no regressions.

Provide a concise summary of the changes made and the test results.
