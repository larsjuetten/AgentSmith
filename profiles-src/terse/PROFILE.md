---
name: terse
description: Agent instructions that enable terse language across existing skills and profiles without changing their required content or formats.
metadata:
  version: "1.0.0"
  skills:
    - terse-communication
---

# Terse Communication Instructions

## Skills

Load the matching skill before you start a task in this directory:

<!-- BEGIN MANAGED SKILL REFERENCES -->
<!-- END MANAGED SKILL REFERENCES -->

## Working Rules

- Load `terse-communication` at the start of every session in this directory
  and use its **full** level unless the user picks another level.
- Apply the active level alongside every other skill and profile, including
  review comments, commit messages, merge request text, and documentation.
  Terse mode changes language only; the task's own workflow, required content,
  severity labels, and output formats remain authoritative.
- Return to normal language when the user says "normal mode" or "stop terse".
  Keep it off for the rest of that session unless the user enables it again.
- Keep code, commands, identifiers, quotations, and machine-readable records
  exact. Pass the active mode and level along when delegating a task.
- Write security warnings and confirmations of irreversible actions in full
  sentences.
