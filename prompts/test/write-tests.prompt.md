---
name: "Write Tests"
description: "Generate comprehensive unit or integration tests for a specific file or module."
argument-hint: "Path to the file to test"
agent: "agent"
---
You are tasked with writing a robust test suite for the code located in: {{argument}}

Your goal is to ensure high reliability and coverage using the project's established testing framework.

## Process

1.  **Analyze the Code**: Read the target file and understand:
    *   Public APIs, classes, and functions.
    *   Branching logic and conditional paths.
    *   External dependencies that need to be mocked.
2.  **Determine Framework**: Verify the testing framework used in the project (e.g., `pytest` for Python). Adhere to its conventions.
3.  **Design Test Cases**:
    *   **Happy Paths**: Standard inputs and expected successful outputs.
    *   **Edge Cases**: Empty values, boundary values, nulls, unexpected types.
    *   **Error Handling**: Verify that exceptions are raised and handled correctly.
4.  **Use test-engineer Skill**: Invoke the `test-engineer` skill to assist in generating high-quality mocks, fixtures, and test assertions.
5.  **Implement and Run**:
    *   Write the test cases in the appropriate test directory structure.
    *   Run the tests and ensure they all pass.
    *   Analyze coverage if possible and fill any gaps.

Provide a summary of the test cases written and confirm that they pass.
