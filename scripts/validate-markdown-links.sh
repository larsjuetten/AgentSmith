#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

errors=0

normalize_target() {
  local target="$1"

  # Trim wrappers used in markdown links like [x](<path>)
  if [[ "$target" == \<*\> ]]; then
    target="${target:1:${#target}-2}"
  fi

  # Drop optional title segment: [x](path "title")
  target="${target%% \"*}"
  target="${target%% \'*}"

  # Decode common escaped spaces used in markdown links
  target="${target//%20/ }"

  printf '%s' "$target"
}

while IFS= read -r file; do
  while IFS= read -r entry; do
    src_file="${entry%%:*}"
    remainder="${entry#*:}"
    src_line="${remainder%%:*}"
    raw_target="${remainder#*:}"

    target="$(normalize_target "$raw_target")"

    # Skip external links, anchors, and empty targets.
    if [[ -z "$target" ]] || [[ "$target" == \#* ]] || [[ "$target" =~ ^https?:// ]] || [[ "$target" =~ ^mailto: ]] || [[ "$target" =~ ^tel: ]]; then
      continue
    fi

    link_path="${target%%#*}"
    if [[ -z "$link_path" ]]; then
      continue
    fi

    if [[ "$link_path" == /* ]]; then
      resolved_path="$repo_root$link_path"
    else
      resolved_path="$(dirname "$src_file")/$link_path"
    fi

    if [[ ! -e "$resolved_path" ]]; then
      echo "ERROR: Broken link in $src_file:$src_line -> $target"
      ((errors++))
    fi
  done < <(
    perl -ne '
      BEGIN { $in_code = 0; $in_managed_references = 0; }
      if (/^<!-- BEGIN MANAGED CATEGORY REFERENCES -->$/) {
        $in_managed_references = 1;
        next;
      }
      if (/^<!-- END MANAGED CATEGORY REFERENCES -->$/) {
        $in_managed_references = 0;
        next;
      }
      next if $in_managed_references;
      if (/^```/) { $in_code = !$in_code; next; }
      next if $in_code;
      while (/\[[^\]]+\]\(([^)]+)\)/g) {
        print "$ARGV:$.:$1\n";
      }
    ' "$file"
  )
done < <(
  find . -type f -name '*.md' \
    -not -path './.git/*' \
    -not -path './.context/*' \
    | sort
)

if [[ $errors -gt 0 ]]; then
  echo ""
  echo "Markdown link validation failed with $errors error(s)."
  exit 1
fi

echo "Markdown link validation passed."