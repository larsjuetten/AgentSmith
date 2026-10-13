---
name: test
description: Agent instructions for directories that contain automated tests.
metadata:
  version: "1.0.0"
  skills:
    - software-engineer
    - test-engineer
---

# Test Instructions

This directory contains automated tests.

## Skills

Load the matching skill before you start a task in this directory:

<!-- BEGIN MANAGED SKILL REFERENCES -->
<!-- END MANAGED SKILL REFERENCES -->

## Working Rules

- Load `test-engineer` before writing, restructuring, or debugging tests.
- Also load `software-engineer` when a test change requires changes to the
  code under test.
- Test observable behavior rather than implementation details.
- Keep tests deterministic: no dependence on wall-clock time, test order,
  network access, or shared global state.
- Never weaken or delete an assertion only to make a failing test pass.
