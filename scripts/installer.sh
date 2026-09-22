#!/usr/bin/env bash
set -euo pipefail
IFS=$'\n\t'

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck disable=SC1091
source "$repo_root/scripts/lib/catalog.sh"

lock_file="$repo_root/skillset.lock"
command_name="install"
target_dir="${SKILLSET_TARGET_DIR:-${HOME}/.agents/skills}"
dry_run=false
force=false
json_output=false
name_filters=()
category_filters=()
selected_names=()

log() {
  printf '%s\n' "$*"
}

usage() {
  cat <<'EOF'
Install and inspect the locked Agent Skill distribution.

USAGE:
  scripts/installer.sh install [OPTIONS]
  scripts/installer.sh overview [OPTIONS]
  scripts/installer.sh [OPTIONS]

COMMANDS:
  install    Install selected skill bundles. This is the default command.
  overview   Show locked categories, skills, versions, and references.

FILTERS:
  --name REGEX       Match canonical skill names. Repeat for OR semantics.
  --category REGEX   Match category values. Repeat for OR semantics.
                     Name and category filter groups combine with AND.

INSTALL OPTIONS:
  --target DIR       Installation root. Default: ~/.agents/skills
  --dry-run          Show selected operations without writing files.
  --force            Replace existing selected skill directories.

OVERVIEW OPTIONS:
  --json             Emit stable JSON on stdout.

GENERAL OPTIONS:
  -h, --help         Show this help and exit.

EXIT STATUS:
  0  Success.
  1  Validation failure, installation failure, or no matching skills.
  2  Invalid arguments or regular expressions.
EOF
}

require_value() {
  local option="$1"
  local count="$2"

  if [[ "$count" -lt 2 ]]; then
    catalog_error "$option requires a value"
    exit 2
  fi
}

parse_args() {
  if [[ $# -gt 0 && ( "$1" == "install" || "$1" == "overview" ) ]]; then
    command_name="$1"
    shift
  fi

  while [[ $# -gt 0 ]]; do
    case "$1" in
      --name)
        require_value "$1" "$#"
        name_filters+=("$2")
        shift 2
        ;;
      --name=*)
        name_filters+=("${1#*=}")
        shift
        ;;
      --category)
        require_value "$1" "$#"
        category_filters+=("$2")
        shift 2
        ;;
      --category=*)
        category_filters+=("${1#*=}")
        shift
        ;;
      --target)
        require_value "$1" "$#"
        target_dir="$2"
        shift 2
        ;;
      --target=*)
        target_dir="${1#*=}"
        shift
        ;;
      --dry-run)
        dry_run=true
        shift
        ;;
      --force)
        force=true
        shift
        ;;
      --json)
        json_output=true
        shift
        ;;
      -h|--help)
        usage
        exit 0
        ;;
      *)
        catalog_error "unknown argument: $1"
        usage >&2
        exit 2
        ;;
    esac
  done

  if [[ "$command_name" == "install" && "$json_output" == true ]]; then
    catalog_error "--json is only valid with overview"
    exit 2
  fi
  if [[ "$command_name" == "overview" && ( "$dry_run" == true || "$force" == true ) ]]; then
    catalog_error "--dry-run and --force are only valid with install"
    exit 2
  fi
  if [[ -z "$target_dir" ]]; then
    catalog_error "--target must not be empty"
    exit 2
  fi
}

validate_regexes() {
  local expression status

  for expression in "${name_filters[@]}" "${category_filters[@]}"; do
    [[ -n "$expression" ]] || {
      catalog_error "filter expressions must not be empty"
      return 2
    }
    status=0
    # Bash returns 2 specifically for an invalid regular expression.
    # shellcheck disable=SC2319
    [[ "" =~ $expression ]] || status=$?
    if [[ $status -eq 2 ]]; then
      catalog_error "invalid POSIX ERE: $expression"
      return 2
    fi
  done
}

matches_any() {
  local value="$1"
  local array_name="$2"
  local -n expressions="$array_name"
  local expression

  if [[ ${#expressions[@]} -eq 0 ]]; then
    return 0
  fi
  for expression in "${expressions[@]}"; do
    if [[ "$value" =~ $expression ]]; then
      return 0
    fi
  done
  return 1
}

matches_categories() {
  local categories_csv="$1"
  local category
  local -a categories

  if [[ ${#category_filters[@]} -eq 0 ]]; then
    return 0
  fi

  IFS=, read -r -a categories <<<"$categories_csv"
  for category in "${categories[@]}"; do
    if matches_any "$category" category_filters; then
      return 0
    fi
  done
  return 1
}

select_skills() {
  local name categories_csv

  selected_names=()
  while IFS=$'\t' read -r name categories_csv; do
    if matches_any "$name" name_filters && matches_categories "$categories_csv"; then
      selected_names+=("$name")
    fi
  done < <(jq -r '.skills[] | [.name, (.categories | join(","))] | @tsv' "$lock_file")

  if [[ ${#selected_names[@]} -eq 0 ]]; then
    catalog_error "no locked skills match the supplied filters"
    return 1
  fi
}

selected_names_json() {
  printf '%s\n' "${selected_names[@]}" | catalog_lines_to_json
}

show_overview_json() {
  local names_json

  names_json="$(selected_names_json)"
  jq --argjson names "$names_json" '
    [.skills[] | select(.name as $name | $names | index($name))] as $selected
    | {
        lockVersion,
        skillsetVersion,
        status: "current",
        categories: [
          .categories[] as $category
          | {
              name: $category,
              skills: [
                $selected[]
                | select(.categories | index($category))
                | .name
              ]
            }
          | select(.skills | length > 0)
        ],
        skills: [
          $selected[]
          | {
              name,
              version,
              description,
              domains,
              categories,
              references: [.references[].target]
            }
        ]
      }
  ' "$lock_file"
}

show_overview_human() {
  local name version description categories domains references category skills
  local names_json

  names_json="$(selected_names_json)"
  log "Skill set: $(jq -r '.skillsetVersion' "$lock_file") (current)"
  log ""
  log "Categories:"
  while IFS=$'\t' read -r category skills; do
    [[ -n "$skills" ]] || continue
    log "  $category: $skills"
  done < <(jq -r --argjson names "$names_json" '
    .categories[] as $category
    | [.skills[] | select(.name as $name | $names | index($name)) | select(.categories | index($category)) | .name] as $skills
    | [$category, ($skills | join(", "))]
    | @tsv
  ' "$lock_file")

  log ""
  log "Skills:"
  while IFS=$'\t' read -r name version categories domains references description; do
    log "  $name $version"
    log "    categories: $categories"
    log "    domains: $domains"
    log "    references: $references"
    log "    $description"
  done < <(jq -r --argjson names "$names_json" '
    .skills[]
    | select(.name as $name | $names | index($name))
    | [
        .name,
        .version,
        (.categories | join(", ")),
        (.domains | join(", ")),
        ([.references[].target] | join(", ")),
        .description
      ]
    | @tsv
  ' "$lock_file")
}

verify_digest() {
  local source="$1"
  local expected="$2"
  local actual

  if [[ ! -f "$repo_root/$source" ]]; then
    catalog_error "locked source is missing: $source"
    return 1
  fi
  actual="$(sha256sum "$repo_root/$source" | awk '{print $1}')"
  if [[ "$actual" != "$expected" ]]; then
    catalog_error "digest mismatch for locked source: $source"
    return 1
  fi
}

verify_selected_sources() {
  local name source digest

  for name in "${selected_names[@]}"; do
    while IFS=$'\t' read -r source digest; do
      verify_digest "$source" "$digest"
    done < <(jq -r --arg name "$name" '
      .skills[]
      | select(.name == $name)
      | (.files[] | [.source, .digest]), (.references[] | [.source, .digest])
      | @tsv
    ' "$lock_file")
  done
}

generate_category_index() {
  local name="$1"
  local category="$2"
  local destination="$3"
  local title reference_name reference_target

  title="${category^} guidance"
  {
    printf '# %s\n\n' "$title"
    printf "Guidance included for the \`%s\` category in \`%s\`.\n\n" "$category" "$name"
    while IFS=$'\t' read -r reference_name reference_target; do
      printf -- '- [%s](./%s)\n' "${reference_name%.md}" "$(basename "$reference_target")"
    done < <(jq -r --arg name "$name" --arg category "$category" '
      .skills[]
      | select(.name == $name)
      | .references[]
      | select(.categories | index($category))
      | [.name, .target]
      | @tsv
    ' "$lock_file")
  } >"$destination"
}

stage_skill() {
  local name="$1"
  local staging_directory="$2"
  local source target digest category

  while IFS=$'\t' read -r source target digest; do
    verify_digest "$source" "$digest"
    mkdir -p -- "$staging_directory/$(dirname "$target")"
    cp -p -- "$repo_root/$source" "$staging_directory/$target"
  done < <(jq -r --arg name "$name" '
    .skills[] | select(.name == $name) | .files[] | [.source, .target, .digest] | @tsv
  ' "$lock_file")

  mkdir -p -- "$staging_directory/references"
  while IFS=$'\t' read -r source target digest; do
    verify_digest "$source" "$digest"
    cp -p -- "$repo_root/$source" "$staging_directory/$target"
  done < <(jq -r --arg name "$name" '
    .skills[] | select(.name == $name) | .references[] | [.source, .target, .digest] | @tsv
  ' "$lock_file")

  while IFS= read -r category; do
    generate_category_index "$name" "$category" "$staging_directory/references/$category.md"
  done < <(jq -r --arg name "$name" '.skills[] | select(.name == $name) | .categories[]' "$lock_file")
}

install_skill() {
  local name="$1"
  local destination="$target_dir/$name"
  local staging_directory backup_directory

  if [[ -e "$destination" && "$force" != true ]]; then
    log "skip  $name (exists; use --force to replace)"
    return
  fi
  if [[ "$dry_run" == true ]]; then
    log "would install $name -> $destination"
    return
  fi

  mkdir -p -- "$target_dir"
  staging_directory="$(mktemp -d "$target_dir/.${name}.tmp.XXXXXX")"
  if ! stage_skill "$name" "$staging_directory"; then
    rm -rf -- "$staging_directory"
    return 1
  fi

  if [[ -e "$destination" ]]; then
    backup_directory="$target_dir/.${name}.backup.$$"
    mv -- "$destination" "$backup_directory"
    if mv -- "$staging_directory" "$destination"; then
      rm -rf -- "$backup_directory"
    else
      mv -- "$backup_directory" "$destination"
      rm -rf -- "$staging_directory"
      return 1
    fi
  else
    mv -- "$staging_directory" "$destination"
  fi

  log "install $name -> $destination"
}

install_selected() {
  local name

  verify_selected_sources
  if [[ "$dry_run" == true ]]; then
    log "Skill set: $(jq -r '.skillsetVersion' "$lock_file")"
    log "Target:    $target_dir"
    log "Mode:      dry-run"
  fi
  for name in "${selected_names[@]}"; do
    install_skill "$name"
  done
}

main() {
  parse_args "$@"
  validate_regexes
  catalog_validate_lock "$lock_file"
  select_skills

  case "$command_name" in
    overview)
      if [[ "$json_output" == true ]]; then
        show_overview_json
      else
        show_overview_human
      fi
      ;;
    install)
      install_selected
      ;;
  esac
}

main "$@"
