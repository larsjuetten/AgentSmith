#!/usr/bin/env bash
set -euo pipefail
IFS=$'\n\t'

if [[ $# -lt 3 || $# -gt 4 || ! ${2:-} =~ ^[1-9][0-9]*$ || ! ${3:-} =~ ^[1-9][0-9]*$ || -z ${1:-} ]]; then
  printf 'Usage: bash lookup-mr.sh HOST PROJECT_ID MR_IID [details|diffs|discussions|pipelines]\n' >&2
  exit 2
fi

endpoint="projects/$2/merge_requests/$3"
case "${4:-details}" in
  details) ;;
  diffs|discussions|pipelines) endpoint="$endpoint/$4" ;;
  *)
    printf 'error: unsupported merge request lookup: %s\n' "$4" >&2
    exit 2
    ;;
esac

exec glab api --hostname "$1" --method GET --paginate "$endpoint"
