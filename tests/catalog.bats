#!/usr/bin/env bats

setup() {
  repo_root="$(cd "$BATS_TEST_DIRNAME/.." && pwd)"
}

@test "committed lock matches source catalog" {
  run "$repo_root/scripts/update-skillset-lock.sh" --check

  [ "$status" -eq 0 ]
  [[ "$output" == *"skillset.lock is valid and current"* ]]
}

@test "catalog parser reads only the first frontmatter block" {
  run bash -c '
    source "$1/scripts/lib/catalog.sh"
    catalog_read_scalar "$1/skills/python-developer/SKILL.md" top name
    catalog_read_scalar "$1/skills/python-developer/SKILL.md" metadata version
  ' _ "$repo_root"

  [ "$status" -eq 0 ]
  [ "${lines[0]}" = "python-developer" ]
  [ "${lines[1]}" = "1.1.0" ]
}

@test "lock inventory is canonical and complete" {
  run jq -e '
    .lockVersion == 1 and
    .skillsetVersion == "1.0.0" and
    .categories == ["development", "documentation", "engineering", "review"] and
    (.skills | length == 13) and
    ([.skills[].name] == ([.skills[].name] | sort | unique))
  ' "$repo_root/skillset.lock"

  [ "$status" -eq 0 ]
}

@test "every locked source has a sha256 digest" {
  run jq -e '
    all(
      .skills[];
      (.files | length > 0) and
      all(.files[]; .digest | test("^[0-9a-f]{64}$")) and
      all(.references[]; .digest | test("^[0-9a-f]{64}$"))
    )
  ' "$repo_root/skillset.lock"

  [ "$status" -eq 0 ]
}

@test "skill categories resolve intersecting references" {
  run jq -e '
    .skills[]
    | select(.name == "python-developer")
    | ([.references[].name] | index("python.md")) != null
      and ([.references[].name] | index("markdown-style-guide.md")) == null
  ' "$repo_root/skillset.lock"

  [ "$status" -eq 0 ]
}

@test "lock check detects source content drift" {
  fixture_root="$BATS_TEST_TMPDIR/drift-repository"
  mkdir -p "$fixture_root"
  cp -a "$repo_root/scripts" "$repo_root/skills" "$repo_root/instructions" \
    "$repo_root/skillset.lock" "$fixture_root/"
  printf '\nDrift.\n' >>"$fixture_root/skills/python-developer/SKILL.md"

  run env CATALOG_REPO_ROOT="$fixture_root" \
    "$fixture_root/scripts/update-skillset-lock.sh" --check

  [ "$status" -eq 1 ]
  [[ "$output" == *"skillset.lock is out of date"* ]]
}

@test "source validation rejects duplicate reference basenames" {
  fixture_root="$BATS_TEST_TMPDIR/collision-repository"
  mkdir -p "$fixture_root/instructions/duplicate"
  cp -a "$repo_root/skills" "$repo_root/instructions" "$fixture_root/"
  cp "$fixture_root/instructions/general/clean-code.md" \
    "$fixture_root/instructions/duplicate/clean-code.md"

  run env CATALOG_REPO_ROOT="$fixture_root" bash -c '
    source "$1/scripts/lib/catalog.sh"
    catalog_validate_sources
  ' _ "$repo_root"

  [ "$status" -eq 1 ]
  [[ "$output" == *"reference basename collision"* ]]
}
