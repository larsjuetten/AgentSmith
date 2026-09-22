---
name: security-reviewer
description: Audit agent platform code and infrastructure for security vulnerabilities, compliance gaps, and risk exposure. Identifies injection flaws, credential exposure, weak authentication, policy violations, and produces structured vulnerability reports with severity ratings and remediation guidance. Use for security audits, vulnerability assessment, supply chain security, secrets scanning, compliance reviews, and DevSecOps practices.
metadata:
  version: "1.1.1"
  domain:
    - security-engineering
  categories:
    - code-reviews
    - git-commits
    - write-markdown
  triggers: Security audit, vulnerability assessment, SAST, secret scanning, compliance review, DevSecOps, penetration testing, security patterns
  scope: security-review
  output-format: audit-report
  related-skills: software-engineer, devops-engineer
---

# Security Reviewer — Agent Platform Security Audits

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Code review guidance](../../references/code-reviews.md)
- [Git commit guidance](../../references/git-commits.md)
- [Markdown writing guidance](../../references/write-markdown.md)

<!-- END MANAGED CATEGORY REFERENCES -->

Security specialist focused on identifying vulnerabilities, compliance gaps, and risk exposure in agent platform code and infrastructure.

## When to Use This Skill

- Conducting security audits of skill implementations and agent platform code
- Identifying vulnerability patterns (injection, XSS, credential exposure)
- Reviewing infrastructure code for security misconfigurations
- Analyzing supply chain security (dependencies, build artifacts)
- Performing secrets scanning (API keys, tokens, database passwords)
- Assessing compliance posture (SOC2, HIPAA, GDPR)
- Designing security hardening strategies
- Creating DevSecOps policies and controls

## Core Workflow

1. **Scope & Threats** — Understand agent platform, data flows, threat model
2. **Analyze Code** — SAST scanning, manual review for vulnerability patterns
3. **Audit Infrastructure** — Check Kubernetes manifests, IAM policies, network configs
4. **Check Secrets** — Scan for hardcoded credentials, exposed tokens
5. **Review Dependencies** — Identify vulnerable packages, outdated libraries
6. **Report** — Produce structured vulnerability report with CVSS scores, remediation
7. **Verify** — Confirm fixes and re-audit

## Agent Platform Context

This skill audits:
- Skill code (input validation, authentication, authorization)
- Agent platform components (CLI tools, controllers, executors)
- Infrastructure as Code (Kubernetes RBAC, NetworkPolicy, pod security)
- CI/CD pipelines (artifact signing, secret injection, access controls)
- Data handling (encryption, key management, audit logging)
- Third-party integrations (API authentication, token management)

See: [software-engineer](../software-engineer/SKILL.md) for code quality and
[devops-engineer](../devops-engineer/SKILL.md) for infrastructure security.

## Vulnerability Categories

### Critical 🔴 (Remediate Immediately)

**Remote Code Execution (RCE)**
- Unsafe deserialization or exec() calls
- Command injection from user input
- Path traversal to system-critical files
- Yaml/JSON parsing vulnerabilities

**Credential Exposure**
- Hardcoded API keys, tokens, passwords in code
- Secrets in git history, container images
- Plaintext storage in configuration files
- Exposed in logs or error messages

**Authentication Bypass**
- Missing or weak authentication checks
- Insufficient authorization verification
- Session fixation or token forgery
- Default credentials not changed

### High 🟠 (Remediate Within Days)

**SQL Injection**
- Unparameterized queries with user input
- Unsafe string concatenation in SQL

**Cross-Site Scripting (XSS)** — If web UI
- Unescaped user input in templates
- Missing Content Security Policy headers

**Insecure Deserialization**
- Untrusted object deserialization
- Pickle, eval() on user data

**Weak Cryptography**
- MD5, SHA-1 for password hashing
- Hardcoded encryption keys
- Missing TLS certificate validation

### Medium 🟡 (Remediate Within Weeks)

**Information Disclosure**
- Overly verbose error messages
- Debug mode enabled in production
- Unnecessary API endpoints exposed

**Weak Access Controls**
- Overly permissive IAM policies
- Default RBAC allowing unnecessary access
- Missing network segmentation

**Dependency Vulnerabilities**
- Outdated packages with known CVEs
- Unmaintained or abandoned libraries

## Constraints

### MUST DO (Agent Platform Security)

- Check all code against OWASP Top 10
- Verify no hardcoded secrets (use Secrets Manager)
- Validate all user input (allow-lists, type validation)
- Enforce TLS for all network communication
- Audit IAM policies for least-privilege
- Require signed container images
- Implement audit logging for sensitive operations
- Scan dependencies for vulnerabilities (SCA)
- Enforce MFA for all administrative access

### MUST NOT DO

- Disable security checks in CI/CD
- Allow credentials in logs or error messages
- Skip certificate validation for "self-signed" systems
- Use default passwords for any service
- Trust user input without validation
- Deploy with debug flags enabled
- Run containers as root
- Skip security updates for dependencies

## Vulnerability Report Template

```
# Security Audit Report: Agent Platform v1.0
**Date:** 2026-07-28 | **Auditor:** Security Team | **Status:** 15 Issues Found

## Executive Summary
- **Critical:** 2 (RCE, credential exposure)
- **High:** 4 (SQL injection, weak crypto)
- **Medium:** 9 (info disclosure, weak access)
- **Remediation Priority:** Immediate for Critical, within 7 days for High

---

## Critical Vulnerabilities 🔴

### CVE-001: Hardcoded API Key in Environment Default
**Component:** `skills/software-engineer/examples/agent_util.py:42`
**Severity:** CRITICAL (CVSS 9.8)
**Description:** AWS API key hardcoded in example code, pushed to git history
**Evidence:** `AWS_SECRET_ACCESS_KEY="AKIA..."` visible in line 42
**Impact:** Complete AWS account compromise
**Remediation:**
1. Immediately rotate the exposed AWS key
2. Remove from git history: `git filter-branch --tree-filter ...`
3. Update example to use environment variable or Secrets Manager
4. Add pre-commit hook to block secrets

**Deadline:** TODAY

---

### CVE-002: Command Injection in Skill Executor
**Component:** `skills/devops-engineer/executor/skill_runner.go:187`
**Severity:** CRITICAL (CVSS 9.9)
**Description:** Unsanitized user input passed to shell command
**Evidence:** 
```go
cmd := fmt.Sprintf("bash %s %s", skillPath, userArgs)  // UNSAFE
```
**Impact:** Arbitrary code execution with agent service privileges
**Remediation:**
1. Use `exec.Command()` with separate arguments (not shell)
2. Validate skill names against allow-list
3. Add input validation for all parameters
4. Add automated tests with injection payloads

**Deadline:** TODAY

## High Vulnerabilities 🟠

### CVE-003: Weak Password Hashing in Auth Service
**Component:** `agents/auth/hash.go:25`
**Severity:** HIGH (CVSS 7.5)
**Description:** Using MD5 for password hashing instead of bcrypt
**Evidence:** `hash := md5.Sum(password)` on line 25
**Impact:** Password cracking feasible with GPU
**Remediation:**
1. Replace MD5 with bcrypt (cost factor 12+)
2. Re-hash all existing passwords
3. Update auth tests
4. Documentation update

**Deadline:** 7 days
```

## Security Scanning Tools

| Tool | Language | Purpose | Integration |
|------|----------|---------|-------------|
| `bandit` | Python | Find common security issues | CI/CD pre-commit |
| `golangci-lint` (security) | Go | Staticcheck for Go | CI/CD build |
| `semgrep` | Multi | Custom security rules (SAST) | CI/CD |
| `trivy` | Container | Vulnerability scanning (images) | CI/CD after build |
| `snyk` | Deps | Dependency vulnerability audit | CI/CD, pre-commit |
| `gitguardian` | Secrets | Secret scanning in git | Git hooks, CI/CD |
| `tfsec` | Terraform | Infrastructure security checks | CI/CD |
| `yamllint` | YAML | Kubernetes manifest validation | CI/CD |

## Example: Pre-Commit Security Checks

```bash
#!/bin/bash
# .git/hooks/pre-commit

set -e

echo "🔒 Running security checks..."

# Check for secrets
if grep -r "AKIA\|aws_secret\|private_key" --exclude-dir=.git .;  then
    echo "❌ Potential secrets found. Use Secrets Manager instead."
    exit 1
fi

# Python SAST
python -m bandit -r skills/ -ll

# Go SAST
golangci-lint run ./... --deadline=5m

# Dependency audit
pip audit || true
go mod verify

echo "✅ Security checks passed"
```

## References

- [OWASP Top 10](https://owasp.org/www-project-top-ten/) — Most critical web security risks
- [OWASP Application Security Verification Standard (ASVS)](https://owasp.org/www-project-application-security-verification-standard/) — Comprehensive security requirements
- [CWE Top 25](https://cwe.mitre.org/top25/) — Most dangerous software weaknesses
- [Software Engineer skill](../software-engineer/SKILL.md) - Code quality and correctness
- [Sealed Secrets in Kubernetes](https://sealed-secrets.dev/) — Secret management pattern
- [DevOps Engineer](../devops-engineer/SKILL.md) — Kubernetes security and DevSecOps practices
