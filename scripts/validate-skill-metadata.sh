#!/usr/bin/env bash
set -euo pipefail
IFS=$'\n\t'

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck disable=SC1091
source "$repo_root/scripts/lib/catalog.sh"

catalog_validate_sources
catalog_validate_lock "$repo_root/skillset.lock"

skill_count="$(jq '.skills | length' "$repo_root/skillset.lock")"
printf 'Skill metadata and lock validation passed for %s skill(s).\n' "$skill_count"
