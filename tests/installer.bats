#!/usr/bin/env bats

setup() {
  repo_root="$(cd "$BATS_TEST_DIRNAME/.." && pwd)"
  target_dir="$BATS_TEST_TMPDIR/target with spaces"
}

@test "overview emits filtered stable JSON" {
  run "$repo_root/scripts/installer.sh" overview \
    --name '^python-developer$' \
    --category '^development$' \
    --json

  [ "$status" -eq 0 ]
  run jq -e '
    .status == "current" and
    (.skills | length == 1) and
    .skills[0].name == "python-developer" and
    .categories[0].name == "development"
  ' <<<"$output"
  [ "$status" -eq 0 ]
}

@test "repeated name filters use OR semantics" {
  run "$repo_root/scripts/installer.sh" overview \
    --name '^python-developer$' \
    --name '^cli-developer$' \
    --json

  [ "$status" -eq 0 ]
  run jq -e '[.skills[].name] == ["cli-developer", "python-developer"]' <<<"$output"
  [ "$status" -eq 0 ]
}

@test "name and category filters use AND semantics" {
  run "$repo_root/scripts/installer.sh" overview \
    --name 'engineer$' \
    --category '^engineering$' \
    --json

  [ "$status" -eq 0 ]
  run jq -e '[.skills[].name] == ["devops-engineer"]' <<<"$output"
  [ "$status" -eq 0 ]
}

@test "valid filters with no matches exit one" {
  run "$repo_root/scripts/installer.sh" overview --name '^missing$'

  [ "$status" -eq 1 ]
  [[ "$output" == *"no locked skills match"* ]]
}

@test "invalid regular expressions exit two" {
  run "$repo_root/scripts/installer.sh" overview --name '['

  [ "$status" -eq 2 ]
  [[ "$output" == *"invalid POSIX ERE"* ]]
}

@test "install provisions only locked category references" {
  run "$repo_root/scripts/installer.sh" install \
    --name '^python-developer$' \
    --target "$target_dir"

  [ "$status" -eq 0 ]
  [ -f "$target_dir/python-developer/SKILL.md" ]
  [ -f "$target_dir/python-developer/references/development.md" ]
  [ -f "$target_dir/python-developer/references/python.md" ]
  [ ! -e "$target_dir/python-developer/references/markdown-style-guide.md" ]
  grep -q './references/development.md' "$target_dir/python-developer/SKILL.md"
  grep -q './python.md' "$target_dir/python-developer/references/development.md"
}

@test "dry run creates no target" {
  run "$repo_root/scripts/installer.sh" install \
    --name '^python-developer$' \
    --target "$target_dir" \
    --dry-run

  [ "$status" -eq 0 ]
  [ ! -e "$target_dir" ]
  [[ "$output" == *"would install python-developer"* ]]
}

@test "force replacement removes stale references" {
  "$repo_root/scripts/installer.sh" install \
    --name '^python-developer$' \
    --target "$target_dir"
  touch "$target_dir/python-developer/references/stale.md"

  run "$repo_root/scripts/installer.sh" install \
    --name '^python-developer$' \
    --target "$target_dir" \
    --force

  [ "$status" -eq 0 ]
  [ ! -e "$target_dir/python-developer/references/stale.md" ]
}

@test "legacy option-only invocation defaults to install" {
  run "$repo_root/scripts/installer.sh" \
    --name '^backlog-builder$' \
    --target "$target_dir"

  [ "$status" -eq 0 ]
  [ -f "$target_dir/backlog-builder/SKILL.md" ]
}
