#!/usr/bin/env bash

CATALOG_REPO_ROOT="${CATALOG_REPO_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"
CATALOG_ALLOWED_CATEGORIES=(development documentation engineering review)
CATALOG_ALLOWED_DOMAINS=(
  development
  documentation
  infrastructure
  product-management
  quality-assurance
  review-operations
  security
)
CATALOG_ALLOWED_SCOPES=(
  backlog-implementation
  infrastructure-implementation
  requirements-engineering
  review-assurance
  review-implementation
  review-integration
  security-review
  skill-implementation
  strategy-and-design
  technical-documentation
  testing-implementation
  tooling-implementation
)
CATALOG_ALLOWED_OUTPUT_FORMATS=(
  architecture-documents
  audit-report
  code
  explanatory-markdown
  gitlab-discussion-comments
  implementation-and-resolution-notes
  manifests
  manifests-and-configs
  markdown-backlog-artifacts
  requirements-specification
  review-report
  test-code-and-plans
)

catalog_error() {
  printf 'error: %s\n' "$*" >&2
}

catalog_require_commands() {
  local command_name

  for command_name in awk find jq sha256sum sort; do
    if ! command -v "$command_name" >/dev/null 2>&1; then
      catalog_error "required command not found: $command_name"
      return 1
    fi
  done
}

catalog_frontmatter() {
  local file="$1"

  awk '
    NR == 1 {
      if ($0 != "---") {
        exit 2
      }
      next
    }
    $0 == "---" {
      closed = 1
      exit
    }
    { print }
    END {
      if (!closed) {
        exit 3
      }
    }
  ' "$file"
}

catalog_strip_quotes() {
  local value="$1"

  if [[ "$value" == \"*\" && "$value" == *\" ]]; then
    value="${value:1:${#value}-2}"
  elif [[ "$value" == \'*\' && "$value" == *\' ]]; then
    value="${value:1:${#value}-2}"
  fi

  printf '%s\n' "$value"
}

catalog_read_scalar() {
  local file="$1"
  local scope="$2"
  local key="$3"
  local value

  value="$({ catalog_frontmatter "$file" || return; } | awk -v scope="$scope" -v key="$key" '
    scope == "top" && $0 ~ ("^" key ":[[:space:]]*") {
      sub("^" key ":[[:space:]]*", "")
      print
      exit
    }
    scope == "metadata" && $0 == "metadata:" {
      in_metadata = 1
      next
    }
    scope == "metadata" && in_metadata && $0 ~ ("^  " key ":[[:space:]]*") {
      sub("^  " key ":[[:space:]]*", "")
      print
      exit
    }
    scope == "metadata" && in_metadata && $0 ~ /^[^ ]/ {
      exit
    }
  ')"

  catalog_strip_quotes "$value"
}

catalog_read_list() {
  local file="$1"
  local scope="$2"
  local key="$3"

  { catalog_frontmatter "$file" || return; } | awk -v scope="$scope" -v key="$key" '
    scope == "top" && $0 == (key ":") {
      in_list = 1
      next
    }
    scope == "top" && in_list && $0 ~ /^  -[[:space:]]+/ {
      sub(/^  -[[:space:]]+/, "")
      print
      next
    }
    scope == "top" && in_list && $0 ~ /^[^ ]/ {
      exit
    }
    scope == "metadata" && $0 == "metadata:" {
      in_metadata = 1
      next
    }
    scope == "metadata" && in_metadata && $0 == ("  " key ":") {
      in_list = 1
      next
    }
    scope == "metadata" && in_list && $0 ~ /^    -[[:space:]]+/ {
      sub(/^    -[[:space:]]+/, "")
      print
      next
    }
    scope == "metadata" && in_list && $0 ~ /^  [^ ]/ {
      exit
    }
    scope == "metadata" && in_metadata && $0 ~ /^[^ ]/ {
      exit
    }
  '
}

catalog_skill_files() {
  find "$CATALOG_REPO_ROOT/skills" -mindepth 2 -maxdepth 2 \
    -type f -name 'SKILL.md' -print | sort
}

catalog_instruction_files() {
  find "$CATALOG_REPO_ROOT/instructions" -type f -name '*.md' -print | sort
}

catalog_contains() {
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

catalog_validate_sorted_unique() {
  local label="$1"
  shift
  local actual expected

  actual="$(printf '%s\n' "$@")"
  expected="$(printf '%s\n' "$@" | sort -u)"
  if [[ "$actual" != "$expected" ]]; then
    catalog_error "$label must be sorted and contain no duplicates"
    return 1
  fi
}

catalog_validate_category_references() {
  local file="$1"
  shift
  local expected_categories=("$@")
  local section actual expected

  section="$(awk '
    /^<!-- BEGIN MANAGED CATEGORY REFERENCES -->$/ { inside = 1; next }
    /^<!-- END MANAGED CATEGORY REFERENCES -->$/ { inside = 0; found_end = 1; exit }
    inside { print }
    END { if (!found_end) exit 1 }
  ' "$file")" || {
    catalog_error "$file: missing managed category references section"
    return 1
  }

  actual="$(printf '%s\n' "$section" \
    | grep -Eo '\./references/[a-z-]+\.md' \
    | sed -e 's#^\./references/##' -e 's/\.md$//' \
    | sort -u || true)"
  expected="$(printf '%s\n' "${expected_categories[@]}" | sort -u)"

  if [[ "$actual" != "$expected" ]]; then
    catalog_error "$file: category reference links do not match metadata.categories"
    return 1
  fi
}

catalog_validate_sources() {
  local errors=0
  local path file name version description directory_name category domain target
  local triggers scope output_format related_skills
  local -a categories domains
  local -A seen_names=()
  local -A seen_targets=()

  catalog_require_commands || return 1

  while IFS= read -r path; do
    if [[ -L "$path" || ! -d "$path" || ! -r "$path/SKILL.md" ]]; then
      catalog_error "invalid skill entry: ${path#"$CATALOG_REPO_ROOT/"}"
      errors=$((errors + 1))
    fi
  done < <(find "$CATALOG_REPO_ROOT/skills" -mindepth 1 -maxdepth 1 -print | sort)

  while IFS= read -r file; do
    if ! catalog_frontmatter "$file" >/dev/null; then
      catalog_error "$file: missing or unclosed first YAML frontmatter block"
      errors=$((errors + 1))
      continue
    fi

    if catalog_frontmatter "$file" | grep -q $'\t'; then
      catalog_error "$file: tabs are not allowed in frontmatter"
      errors=$((errors + 1))
    fi
    if catalog_frontmatter "$file" | grep -Eq '^ {1}[^ ]|^ {3}[^ ]'; then
      catalog_error "$file: unsupported frontmatter indentation"
      errors=$((errors + 1))
    fi

    name="$(catalog_read_scalar "$file" top name)"
    description="$(catalog_read_scalar "$file" top description)"
    version="$(catalog_read_scalar "$file" metadata version)"
    triggers="$(catalog_read_scalar "$file" metadata triggers)"
    scope="$(catalog_read_scalar "$file" metadata scope)"
    output_format="$(catalog_read_scalar "$file" metadata output-format)"
    related_skills="$(catalog_read_scalar "$file" metadata related-skills)"
    directory_name="$(basename "$(dirname "$file")")"
    mapfile -t categories < <(catalog_read_list "$file" metadata categories)
    mapfile -t domains < <(catalog_read_list "$file" metadata domain)

    if [[ ! "$name" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]]; then
      catalog_error "$file: invalid canonical skill name '$name'"
      errors=$((errors + 1))
    elif [[ "$name" != "$directory_name" ]]; then
      catalog_error "$file: skill name '$name' does not match directory '$directory_name'"
      errors=$((errors + 1))
    elif [[ -n "${seen_names[$name]:-}" ]]; then
      catalog_error "$file: duplicate skill name '$name'"
      errors=$((errors + 1))
    else
      seen_names[$name]="$file"
    fi

    if [[ -z "$description" ]]; then
      catalog_error "$file: missing description"
      errors=$((errors + 1))
    fi
    if [[ ! "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
      catalog_error "$file: invalid semantic version '$version'"
      errors=$((errors + 1))
    fi
    if [[ -z "$triggers" || -z "$related_skills" ]]; then
      catalog_error "$file: metadata.triggers and metadata.related-skills are required"
      errors=$((errors + 1))
    fi
    if ! catalog_contains "$scope" "${CATALOG_ALLOWED_SCOPES[@]}"; then
      catalog_error "$file: unsupported scope '$scope'"
      errors=$((errors + 1))
    fi
    if ! catalog_contains "$output_format" "${CATALOG_ALLOWED_OUTPUT_FORMATS[@]}"; then
      catalog_error "$file: unsupported output format '$output_format'"
      errors=$((errors + 1))
    fi
    if [[ ${#categories[@]} -eq 0 ]]; then
      catalog_error "$file: metadata.categories must be a non-empty list"
      errors=$((errors + 1))
    fi
    if [[ ${#domains[@]} -eq 0 ]]; then
      catalog_error "$file: metadata.domain must be a non-empty list"
      errors=$((errors + 1))
    fi

    catalog_validate_sorted_unique "$file: metadata.categories" "${categories[@]}" || errors=$((errors + 1))
    catalog_validate_sorted_unique "$file: metadata.domain" "${domains[@]}" || errors=$((errors + 1))

    for category in "${categories[@]}"; do
      if ! catalog_contains "$category" "${CATALOG_ALLOWED_CATEGORIES[@]}"; then
        catalog_error "$file: unsupported category '$category'"
        errors=$((errors + 1))
      fi
    done
    for domain in "${domains[@]}"; do
      if ! catalog_contains "$domain" "${CATALOG_ALLOWED_DOMAINS[@]}"; then
        catalog_error "$file: unsupported domain '$domain'"
        errors=$((errors + 1))
      fi
    done

    for category in "${CATALOG_ALLOWED_CATEGORIES[@]}"; do
      if [[ -e "$(dirname "$file")/references/$category.md" ]]; then
        catalog_error "$file: source file collides with generated category index '$category.md'"
        errors=$((errors + 1))
      fi
    done
    while IFS= read -r path; do
      target="$(basename "$path")"
      if [[ -e "$(dirname "$file")/references/$target" ]]; then
        catalog_error "$file: source file collides with resolved reference '$target'"
        errors=$((errors + 1))
      fi
    done < <(catalog_instruction_files)

    catalog_validate_category_references "$file" "${categories[@]}" || errors=$((errors + 1))
  done < <(catalog_skill_files)

  while IFS= read -r file; do
    if ! catalog_frontmatter "$file" >/dev/null; then
      catalog_error "$file: missing or unclosed first YAML frontmatter block"
      errors=$((errors + 1))
      continue
    fi

    if catalog_frontmatter "$file" | grep -q $'\t'; then
      catalog_error "$file: tabs are not allowed in frontmatter"
      errors=$((errors + 1))
    fi
    if catalog_frontmatter "$file" | grep -Eq '^ {1}[^ ]|^ {3}[^ ]'; then
      catalog_error "$file: unsupported frontmatter indentation"
      errors=$((errors + 1))
    fi

    description="$(catalog_read_scalar "$file" top description)"
    mapfile -t categories < <(catalog_read_list "$file" top categories)
    target="$(basename "$file")"

    for category in "${CATALOG_ALLOWED_CATEGORIES[@]}"; do
      if [[ "$target" == "$category.md" ]]; then
        catalog_error "$file: basename collides with generated category index '$target'"
        errors=$((errors + 1))
      fi
    done

    if [[ -z "$description" ]]; then
      catalog_error "$file: missing description"
      errors=$((errors + 1))
    fi
    if [[ ${#categories[@]} -eq 0 ]]; then
      catalog_error "$file: categories must be a non-empty list"
      errors=$((errors + 1))
    fi
    catalog_validate_sorted_unique "$file: categories" "${categories[@]}" || errors=$((errors + 1))

    for category in "${categories[@]}"; do
      if ! catalog_contains "$category" "${CATALOG_ALLOWED_CATEGORIES[@]}"; then
        catalog_error "$file: unsupported category '$category'"
        errors=$((errors + 1))
      fi
    done

    if [[ -n "${seen_targets[$target]:-}" ]]; then
      catalog_error "reference basename collision for '$target': $file and ${seen_targets[$target]}"
      errors=$((errors + 1))
    else
      seen_targets[$target]="$file"
    fi
  done < <(catalog_instruction_files)

  [[ $errors -eq 0 ]]
}

catalog_lines_to_json() {
  jq -Rsc 'split("\n") | map(select(length > 0))'
}

catalog_lists_intersect() {
  local left_name="$1"
  local right_name="$2"
  local -n left_values="$left_name"
  local -n right_values="$right_name"
  local left right

  for left in "${left_values[@]}"; do
    for right in "${right_values[@]}"; do
      if [[ "$left" == "$right" ]]; then
        return 0
      fi
    done
  done
  return 1
}

catalog_build_lock_json() {
  local skillset_version="$1"
  local temporary_directory instructions_file skills_file files_file references_file
  local file source name version description digest target category
  local categories_json skill_categories_json domains_json files_json references_json
  local -a categories domains instruction_categories

  if [[ ! "$skillset_version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    catalog_error "invalid skill-set semantic version: $skillset_version"
    return 2
  fi
  catalog_validate_sources || return 1

  temporary_directory="$(mktemp -d)"
  instructions_file="$temporary_directory/instructions.jsonl"
  skills_file="$temporary_directory/skills.jsonl"
  : >"$instructions_file"
  : >"$skills_file"

  while IFS= read -r file; do
    source="${file#"$CATALOG_REPO_ROOT/"}"
    name="$(basename "$file")"
    digest="$(sha256sum "$file" | awk '{print $1}')"
    categories_json="$(catalog_read_list "$file" top categories | catalog_lines_to_json)"
    jq -cn \
      --arg name "$name" \
      --arg source "$source" \
      --arg digest "$digest" \
      --argjson categories "$categories_json" \
      '{name: $name, source: $source, digest: $digest, categories: $categories}' \
      >>"$instructions_file"
  done < <(catalog_instruction_files)

  while IFS= read -r file; do
    source="${file#"$CATALOG_REPO_ROOT/"}"
    name="$(catalog_read_scalar "$file" top name)"
    version="$(catalog_read_scalar "$file" metadata version)"
    description="$(catalog_read_scalar "$file" top description)"
    mapfile -t categories < <(catalog_read_list "$file" metadata categories)
    mapfile -t domains < <(catalog_read_list "$file" metadata domain)
    skill_categories_json="$(printf '%s\n' "${categories[@]}" | catalog_lines_to_json)"
    domains_json="$(printf '%s\n' "${domains[@]}" | catalog_lines_to_json)"

    files_file="$temporary_directory/${name}.files.jsonl"
    references_file="$temporary_directory/${name}.references.jsonl"
    : >"$files_file"
    : >"$references_file"

    while IFS= read -r source_file; do
      source="${source_file#"$CATALOG_REPO_ROOT/"}"
      target="${source_file#"$(dirname "$file")/"}"
      digest="$(sha256sum "$source_file" | awk '{print $1}')"
      jq -cn --arg source "$source" --arg target "$target" --arg digest "$digest" \
        '{source: $source, target: $target, digest: $digest}' >>"$files_file"
    done < <(find "$(dirname "$file")" -type f -print | sort)

    while IFS= read -r source_file; do
      mapfile -t instruction_categories < <(catalog_read_list "$source_file" top categories)
      if ! catalog_lists_intersect categories instruction_categories; then
        continue
      fi
      source="${source_file#"$CATALOG_REPO_ROOT/"}"
      target="references/$(basename "$source_file")"
      digest="$(sha256sum "$source_file" | awk '{print $1}')"
      categories_json="$(printf '%s\n' "${instruction_categories[@]}" | catalog_lines_to_json)"
      jq -cn \
        --arg name "$(basename "$source_file")" \
        --arg source "$source" \
        --arg target "$target" \
        --arg digest "$digest" \
        --argjson categories "$categories_json" \
        '{name: $name, source: $source, target: $target, digest: $digest, categories: $categories}' \
        >>"$references_file"
    done < <(catalog_instruction_files)

    files_json="$(jq -sc 'sort_by(.target)' "$files_file")"
    references_json="$(jq -sc 'sort_by(.target)' "$references_file")"
    source="${file#"$CATALOG_REPO_ROOT/"}"
    jq -cn \
      --arg name "$name" \
      --arg version "$version" \
      --arg description "$description" \
      --arg source "$source" \
      --argjson domains "$domains_json" \
      --argjson categories "$skill_categories_json" \
      --argjson files "$files_json" \
      --argjson references "$references_json" \
      '{name: $name, version: $version, description: $description, source: $source, domains: $domains, categories: $categories, files: $files, references: $references}' \
      >>"$skills_file"
  done < <(catalog_skill_files)

  jq -S -n \
    --arg skillset_version "$skillset_version" \
    --argjson categories "$(printf '%s\n' "${CATALOG_ALLOWED_CATEGORIES[@]}" | catalog_lines_to_json)" \
    --slurpfile skills "$skills_file" \
    '{lockVersion: 1, skillsetVersion: $skillset_version, categories: $categories, skills: ($skills | sort_by(.name))}'

  rm -rf -- "$temporary_directory"
}

catalog_validate_lock() {
  local lock_file="${1:-$CATALOG_REPO_ROOT/skillset.lock}"
  local version temporary_lock

  catalog_require_commands || return 1
  if [[ ! -r "$lock_file" ]]; then
    catalog_error "lock file not found: $lock_file"
    return 1
  fi
  if ! jq -e '
    .lockVersion == 1 and
    (.skillsetVersion | test("^[0-9]+\\.[0-9]+\\.[0-9]+$")) and
    (.categories | type == "array") and
    (.skills | type == "array")
  ' "$lock_file" >/dev/null; then
    catalog_error "invalid lock schema: $lock_file"
    return 1
  fi

  version="$(jq -r '.skillsetVersion' "$lock_file")"
  temporary_lock="$(mktemp)"
  catalog_build_lock_json "$version" >"$temporary_lock" || {
    rm -f -- "$temporary_lock"
    return 1
  }

  if ! cmp -s "$temporary_lock" "$lock_file"; then
    catalog_error "skillset.lock is out of date; run scripts/update-skillset-lock.sh"
    diff -u "$lock_file" "$temporary_lock" >&2 || true
    rm -f -- "$temporary_lock"
    return 1
  fi

  rm -f -- "$temporary_lock"
}
