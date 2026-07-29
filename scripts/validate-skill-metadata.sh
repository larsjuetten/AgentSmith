#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

target_files=(
  "skills/backlog-builder/SKILL.md"
  "skills/cli-developer/SKILL.md"
  "skills/cloud-architect/SKILL.md"
  "skills/code-reviewer/SKILL.md"
  "skills/devops-engineer/SKILL.md"
  "skills/gitlab-mr-resolve/SKILL.md"
  "skills/gitlab-mr-review/SKILL.md"
  "skills/kubernetes-specialist/SKILL.md"
  "skills/python-developer/SKILL.md"
  "skills/requirement-engineer/SKILL.md"
  "skills/security-reviewer/SKILL.md"
  "skills/tech-explainer/SKILL.md"
  "skills/test-engineer/SKILL.md"
)

required_keys=(
  "version"
  "domain"
  "triggers"
  "scope"
  "output-format"
  "related-skills"
)

allowed_domains=(
  "development"
  "documentation"
  "infrastructure"
  "product-management"
  "quality-assurance"
  "review-operations"
  "security"
)

allowed_scopes=(
  "backlog-implementation"
  "infrastructure-implementation"
  "requirements-engineering"
  "review-assurance"
  "review-implementation"
  "review-integration"
  "security-review"
  "skill-implementation"
  "strategy-and-design"
  "technical-documentation"
  "testing-implementation"
  "tooling-implementation"
)

allowed_output_formats=(
  "architecture-documents"
  "audit-report"
  "code"
  "explanatory-markdown"
  "gitlab-discussion-comments"
  "implementation-and-resolution-notes"
  "manifests"
  "manifests-and-configs"
  "markdown-backlog-artifacts"
  "requirements-specification"
  "review-report"
  "test-code-and-plans"
)

contains_value() {
  local needle="$1"
  shift
  local value
  for value in "$@"; do
    if [[ "$value" == "$needle" ]]; then
      return 0
    fi
  done
  return 1
}

read_frontmatter() {
  local file="$1"
  awk '
    NR == 1 && $0 == "---" { in_fm = 1; next }
    in_fm && $0 == "---" { exit }
    in_fm { print }
  ' "$file"
}

errors=0

for file in "${target_files[@]}"; do
  if [[ ! -f "$file" ]]; then
    echo "ERROR: Missing target file: $file"
    ((errors++))
    continue
  fi

  frontmatter="$(read_frontmatter "$file")"

  if [[ -z "$frontmatter" ]]; then
    echo "ERROR: No YAML frontmatter found in $file"
    ((errors++))
    continue
  fi

  if ! grep -q '^metadata:$' <<<"$frontmatter"; then
    echo "ERROR: Missing metadata block in $file"
    ((errors++))
    continue
  fi

  for key in "${required_keys[@]}"; do
    if ! grep -Eq "^[[:space:]]+$key:" <<<"$frontmatter"; then
      echo "ERROR: Missing metadata key '$key' in $file"
      ((errors++))
    fi
  done

  domain="$(sed -n 's/^[[:space:]]\+domain:[[:space:]]*//p' <<<"$frontmatter" | head -n 1)"
  scope="$(sed -n 's/^[[:space:]]\+scope:[[:space:]]*//p' <<<"$frontmatter" | head -n 1)"
  output_format="$(sed -n 's/^[[:space:]]\+output-format:[[:space:]]*//p' <<<"$frontmatter" | head -n 1)"

  if [[ -n "$domain" ]] && ! contains_value "$domain" "${allowed_domains[@]}"; then
    echo "ERROR: Invalid domain '$domain' in $file"
    ((errors++))
  fi

  if [[ -n "$scope" ]] && ! contains_value "$scope" "${allowed_scopes[@]}"; then
    echo "ERROR: Invalid scope '$scope' in $file"
    ((errors++))
  fi

  if [[ -n "$output_format" ]] && ! contains_value "$output_format" "${allowed_output_formats[@]}"; then
    echo "ERROR: Invalid output-format '$output_format' in $file"
    ((errors++))
  fi
done

if [[ $errors -gt 0 ]]; then
  echo ""
  echo "Skill metadata validation failed with $errors error(s)."
  exit 1
fi

echo "Skill metadata validation passed for ${#target_files[@]} file(s)."
