#!/usr/bin/env bash
set -euo pipefail
IFS=$'\n\t'

if [[ $# -ne 3 || ! ${2:-} =~ ^[1-9][0-9]*$ || ! ${3:-} =~ ^[1-9][0-9]*$ || -z ${1:-} ]]; then
  printf 'Usage: bash lookup-discussions.sh HOST PROJECT_ID MR_IID\n' >&2
  exit 2
fi

exec glab api --hostname "$1" --method GET --paginate "projects/$2/merge_requests/$3/discussions"
