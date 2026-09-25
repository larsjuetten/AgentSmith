---
name: infrastructure
description: Agent instructions for directories that contain infrastructure, deployment, and CI/CD definitions.
metadata:
  version: "1.0.0"
  skills:
    - cloud-architect
    - devops-engineer
    - security-reviewer
---

# Infrastructure Instructions

This directory contains infrastructure, deployment, and CI/CD definitions.

## Skills

Load the matching skill before you start a task in this directory:

<!-- BEGIN MANAGED SKILL REFERENCES -->
<!-- END MANAGED SKILL REFERENCES -->

## Working Rules

- Load `devops-engineer` before changing pipelines, container images,
  Kubernetes manifests, Helm charts, or Terraform code.
- Load `cloud-architect` for architecture, cost, multi-region, or disaster
  recovery decisions.
- Also load `security-reviewer` when a change touches identities,
  permissions, network exposure, or secrets.
- Never commit credentials; reference secrets from the configured secret
  store.
- Prefer declarative, reproducible changes and show a plan or dry run before
  applying anything to shared environments.
