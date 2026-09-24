"""Command-line interface for repository skill-set maintenance."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn

from .catalog import REFERENCES_SOURCE_DIR, SKILLS_SOURCE_DIR
from .errors import SkillsetError, UsageError


class ArgumentParser(argparse.ArgumentParser):
    """Argument parser that maps usage errors to the documented exit status."""

    def error(self, message: str) -> NoReturn:
        """Raise a usage error instead of terminating inside argparse."""
        raise UsageError(message)


def repository_root() -> Path:
    """Return the repository root containing the support directory."""
    candidates = (Path.cwd(), Path(__file__).resolve().parents[3])
    for candidate in candidates:
        if all(
            (candidate / name).exists()
            for name in (SKILLS_SOURCE_DIR, REFERENCES_SOURCE_DIR)
        ):
            return candidate
    raise SkillsetError("cannot locate a skill-set repository")


def _target_path(value: str) -> Path:
    if not value:
        raise argparse.ArgumentTypeError("target must not be empty")
    return Path(value)


def build_parser() -> ArgumentParser:
    """Build the public command-line parser."""
    parser = ArgumentParser(
        prog="skillset",
        description="Maintain and install the locked Agent Skill distribution.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    lock_parser = subparsers.add_parser(
        "lock", help="Generate or validate the committed lock file."
    )
    version_group = lock_parser.add_mutually_exclusive_group()
    version_group.add_argument("--version")
    version_group.add_argument("--bump", choices=("major", "minor", "patch"))
    lock_parser.add_argument("--check", action="store_true")

    for command in ("overview", "install"):
        command_parser = subparsers.add_parser(
            command, help=f"{command.capitalize()} locked skill bundles."
        )
        command_parser.add_argument("--name", action="append", default=[])
        command_parser.add_argument("--category", action="append", default=[])
        if command == "overview":
            command_parser.add_argument("--json", action="store_true")
        else:
            command_parser.add_argument("--target", type=_target_path)
            command_parser.add_argument("--dry-run", action="store_true")
            command_parser.add_argument("--force", action="store_true")

    subparsers.add_parser("validate", help="Validate source metadata and the lock.")
    subparsers.add_parser("validate-links", help="Validate local Markdown links.")
    return parser


def normalize_legacy_args(arguments: Sequence[str]) -> list[str]:
    """Map option-only invocation to the legacy default install command."""
    normalized = list(arguments)
    commands = {"lock", "overview", "install", "validate", "validate-links"}
    if not normalized:
        normalized.append("install")
    elif normalized[0] not in commands and normalized[0] not in {
        "-h",
        "--help",
    }:
        normalized.insert(0, "install")
    return normalized


def run(arguments: Sequence[str], repo_root: Path | None = None) -> int:
    """Run the CLI and return its process exit status."""
    namespace = build_parser().parse_args(normalize_legacy_args(arguments))
    root = repo_root or repository_root()

    if namespace.command == "lock":
        from .lockfile import run_lock_command

        return run_lock_command(root, namespace)
    if namespace.command == "overview":
        from .installer import run_overview_command

        return run_overview_command(root, namespace)
    if namespace.command == "install":
        from .installer import run_install_command

        return run_install_command(root, namespace)
    if namespace.command == "validate":
        from .catalog import run_validate_command

        return run_validate_command(root)

    from .markdown_links import run_validate_links_command

    return run_validate_links_command(root)


def main(arguments: Sequence[str] | None = None) -> int:
    """Run the CLI, rendering expected failures as concise diagnostics."""
    try:
        return run(sys.argv[1:] if arguments is None else arguments)
    except UsageError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except SkillsetError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
