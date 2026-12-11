---
name: source-code
description: Agent instructions for directories that contain production source code.
metadata:
  version: "1.1.1"
  skills:
    - security-reviewer
    - software-engineer
    - devops-engineer
    - create-gitlab-merge-request-discussion
---

# Source Code Instructions

This directory contains production source code.

## Skills

Load the matching skill before you start a task in this directory:

<!-- BEGIN MANAGED SKILL REFERENCES -->
<!-- END MANAGED SKILL REFERENCES -->

## Working Rules

- Load `software-engineer` before implementing, refactoring, debugging, or
  reviewing code.
- Also load `devops-engineer` before changing pipelines, container images,
  Kubernetes manifests, Helm charts, or Terraform code.
- Also load `security-reviewer` when a change touches authentication,
  authorization, input parsing, cryptography, secrets, or dependencies.
- Also load `create-gitlab-merge-request-discussion` before reviewing a GitLab merge
  request or writing review discussions for it.
- Follow the conventions of the surrounding code before introducing new
  patterns.
- Keep changes focused on the task and leave unrelated code untouched.
- Add or update tests with every behavior change.
