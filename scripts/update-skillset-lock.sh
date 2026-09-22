#!/usr/bin/env bash
set -euo pipefail
IFS=$'\n\t'

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck disable=SC1091
source "$repo_root/scripts/lib/catalog.sh"

lock_file="$repo_root/skillset.lock"
requested_version=""
bump=""
check_only=false

usage() {
  cat <<'EOF'
Generate or validate the committed skill-set lock.

USAGE:
  scripts/update-skillset-lock.sh [--version VERSION | --bump LEVEL]
  scripts/update-skillset-lock.sh --check

OPTIONS:
  --version VERSION  Set an explicit semantic skill-set version.
  --bump LEVEL       Bump the current version: major, minor, or patch.
  --check            Validate source metadata and lock freshness without writing.
  -h, --help         Show this help and exit.
EOF
}

parse_args() {
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --version)
        [[ $# -ge 2 ]] || { catalog_error "--version requires a value"; exit 2; }
        requested_version="$2"
        shift 2
        ;;
      --version=*)
        requested_version="${1#*=}"
        shift
        ;;
      --bump)
        [[ $# -ge 2 ]] || { catalog_error "--bump requires a value"; exit 2; }
        bump="$2"
        shift 2
        ;;
      --bump=*)
        bump="${1#*=}"
        shift
        ;;
      --check)
        check_only=true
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

  if [[ -n "$requested_version" && -n "$bump" ]]; then
    catalog_error "--version and --bump are mutually exclusive"
    exit 2
  fi
  if [[ "$check_only" == true && ( -n "$requested_version" || -n "$bump" ) ]]; then
    catalog_error "--check cannot be combined with --version or --bump"
    exit 2
  fi
}

current_version() {
  if [[ -r "$lock_file" ]] && jq -e '.skillsetVersion' "$lock_file" >/dev/null 2>&1; then
    jq -r '.skillsetVersion' "$lock_file"
  else
    printf '1.0.0\n'
  fi
}

bump_version() {
  local version="$1"
  local level="$2"
  local major minor patch

  IFS=. read -r major minor patch <<<"$version"
  case "$level" in
    major)
      printf '%s.0.0\n' "$((major + 1))"
      ;;
    minor)
      printf '%s.%s.0\n' "$major" "$((minor + 1))"
      ;;
    patch)
      printf '%s.%s.%s\n' "$major" "$minor" "$((patch + 1))"
      ;;
    *)
      catalog_error "invalid bump level '$level'; expected major, minor, or patch"
      return 2
      ;;
  esac
}

main() {
  local version temporary_lock

  parse_args "$@"

  if [[ "$check_only" == true ]]; then
    catalog_validate_lock "$lock_file"
    printf 'skillset.lock is valid and current.\n'
    return
  fi

  version="${requested_version:-$(current_version)}"
  if [[ -n "$bump" ]]; then
    version="$(bump_version "$version" "$bump")"
  fi

  temporary_lock="$(mktemp)"
  trap 'rm -f -- "$temporary_lock"' EXIT
  catalog_build_lock_json "$version" >"$temporary_lock"
  mv -f -- "$temporary_lock" "$lock_file"
  trap - EXIT

  printf 'Updated skillset.lock to version %s.\n' "$version"
}

main "$@"
