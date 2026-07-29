#!/usr/bin/env bash
#
# installer.sh — Install custom instructions and prompts for AI coding agents.
#
# Copies this repository's `instructions/` and `prompts/` into the global,
# user-scoped location of the selected coding agent so they are available across
# all projects.
#
# Default agent is GitHub Copilot (VS Code). In WSL2 its user prompts live in:
#   ~/.vscode-server/data/User/prompts/
#
# Instruction files (instructions/**/*.md) are copied there and renamed to
# `<basename>.instructions.md`. Prompt files (prompts/**/*.prompt.md) are copied
# with their name unchanged. Both file types share the same flat destination.
#
# Usage:
#   scripts/installer.sh [--agent NAME] [--dry-run] [--force] [--help]
#
# See --help for details.

set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Defaults (overridable via flags / environment).
agent="github-copilot"
dry_run=false
force=false
VSCODE_PROMPTS_DIR="${VSCODE_PROMPTS_DIR:-${HOME}/.vscode-server/data/User/prompts}"

log() { printf '%s\n' "$*"; }
err() { printf 'error: %s\n' "$*" >&2; }

usage() {
  cat <<'EOF'
Install custom instructions and prompts for an AI coding agent.

USAGE:
  scripts/installer.sh [OPTIONS]

OPTIONS:
  --agent NAME   Target agentic framework. Default: github-copilot.
                 Supported: github-copilot
                 Accepted (not yet implemented): claude-code, gemini-cli
  --dry-run      Show what would be installed without writing any files.
  --force        Overwrite existing files at the destination.
  -h, --help     Show this help and exit.

ENVIRONMENT:
  VSCODE_PROMPTS_DIR   Override the github-copilot destination directory.
                       Default: ~/.vscode-server/data/User/prompts

BEHAVIOR:
  instructions/**/*.md    -> <dest>/<basename>.instructions.md
  prompts/**/*.prompt.md  -> <dest>/<basename>.prompt.md

  Existing files are skipped unless --force is given. Instruction file names
  are flattened; a basename collision is a fatal error.

EXAMPLES:
  scripts/installer.sh --dry-run
  scripts/installer.sh
  scripts/installer.sh --force
  scripts/installer.sh --agent github-copilot
EOF
}

parse_args() {
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --agent)
        [[ $# -ge 2 ]] || { err "--agent requires a value"; exit 2; }
        agent="$2"
        shift 2
        ;;
      --agent=*)
        agent="${1#*=}"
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
      -h|--help)
        usage
        exit 0
        ;;
      *)
        err "unknown argument: $1"
        usage >&2
        exit 2
        ;;
    esac
  done
}

# copy_file SRC DEST — copy honoring --dry-run and --force.
# Returns 0 when the file was (or would be) copied, 1 when skipped.
copy_file() {
  local src="$1" dest="$2"

  if [[ -e "$dest" && "$force" != true ]]; then
    log "  skip   $(basename "$dest") (exists; use --force to overwrite)"
    return 1
  fi

  if [[ "$dry_run" == true ]]; then
    log "  would  $(basename "$dest")"
  else
    cp -f -- "$src" "$dest"
    log "  copy   $(basename "$dest")"
  fi
  return 0
}

install_github_copilot() {
  local dest_dir="$VSCODE_PROMPTS_DIR"
  local instr_dir="${repo_root}/instructions"
  local prompt_dir="${repo_root}/prompts"

  [[ -d "$instr_dir" ]] || { err "instructions directory not found: $instr_dir"; exit 1; }
  [[ -d "$prompt_dir" ]] || { err "prompts directory not found: $prompt_dir"; exit 1; }

  log "Agent:       github-copilot"
  log "Source:      $repo_root"
  log "Destination: $dest_dir"
  [[ "$dry_run" == true ]] && log "Mode:        dry-run (no files written)"
  log ""

  if [[ "$dry_run" != true ]]; then
    mkdir -p -- "$dest_dir"
  fi

  local copied=0 skipped=0
  local -A seen_targets=()

  # Instructions: flatten and rename to *.instructions.md; detect collisions.
  log "Instructions:"
  local src base target
  while IFS= read -r -d '' src; do
    base="$(basename "$src")"
    base="${base%.md}"
    target="${base}.instructions.md"

    if [[ -n "${seen_targets[$target]:-}" ]]; then
      err "instruction name collision: '$target' from '$src' and '${seen_targets[$target]}'"
      exit 1
    fi
    seen_targets[$target]="$src"

    if copy_file "$src" "${dest_dir}/${target}"; then
      copied=$((copied + 1))
    else
      skipped=$((skipped + 1))
    fi
  done < <(find "$instr_dir" -type f -name '*.md' -print0 | sort -z)

  # Prompts: keep name as-is.
  log ""
  log "Prompts:"
  while IFS= read -r -d '' src; do
    target="$(basename "$src")"
    if copy_file "$src" "${dest_dir}/${target}"; then
      copied=$((copied + 1))
    else
      skipped=$((skipped + 1))
    fi
  done < <(find "$prompt_dir" -type f -name '*.prompt.md' -print0 | sort -z)

  log ""
  log "Summary: ${copied} copied, ${skipped} skipped."
  [[ "$dry_run" == true ]] && log "Dry-run only — re-run without --dry-run to apply."
}

install_not_implemented() {
  local name="$1"
  err "agent '${name}' is not yet implemented."
  err "Currently supported: github-copilot (default)."
  exit 2
}

main() {
  parse_args "$@"

  case "$agent" in
    github-copilot)
      install_github_copilot
      ;;
    claude-code|gemini-cli)
      install_not_implemented "$agent"
      ;;
    *)
      err "unknown agent: '${agent}'"
      err "Supported: github-copilot, claude-code, gemini-cli"
      exit 2
      ;;
  esac
}

main "$@"

