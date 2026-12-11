#!/usr/bin/env bash
set -euo pipefail
IFS=$'\n\t'

if [[ $# -lt 2 || -z ${1:-} || ! ${2:-} =~ ^[1-9][0-9]*$ ]]; then
  printf 'Usage: bash lookup-issues.sh HOST PROJECT_ID [key=value ...]\n' >&2
  exit 2
fi

host="$1"
project_id="$2"
shift 2
fields=()
for field in "$@"; do
  if [[ ! "$field" =~ ^[a-zA-Z_][a-zA-Z_0-9]*= || "$field" == page=* || "$field" == per_page=* ]]; then
    printf 'error: expected a key=value issue filter, excluding pagination controls: %s\n' "$field" >&2
    exit 2
  fi
  fields+=(--raw-field "$field")
done

exec glab api --hostname "$host" --method GET --paginate "projects/$project_id/issues" "${fields[@]}"
