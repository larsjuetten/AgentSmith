"""Command-line interface for repository skill set maintenance."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn

from .catalog import REFERENCES_SOURCE_DIR, SKILLS_SOURCE_DIR
from .errors import SkillsetError, UsageError

_EXIT_STATUS = """\
Exit status:
  0  success
  1  validation or installation failure, including no matching skills
  2  invalid arguments or regular expressions"""

_FILTERS = """\
Filters are Python regular expressions matched with re.search (unanchored).
Repeated filters of one kind combine with OR; --name and --category with AND."""

_TOP_EPILOG = f"""\
Run 'skillset <command> --help' for command options.

{_EXIT_STATUS}
"""

_OVERVIEW_EPILOG = f"""\
{_FILTERS}

Examples:
  skillset overview --name '^software-engineer$'
  skillset overview --category 'coding-(python|golang)' --json
"""

_INSTALL_EPILOG = f"""\
Target: --target, else $SKILLSET_TARGET_DIR, else ~/.agents.
Existing skills are skipped unless --force is set. --force also removes a
legacy shared <target>/references directory.

{_FILTERS}

Examples:
  skillset install --name '^software-engineer$' --dry-run
  SKILLSET_TARGET_DIR=/tmp/skills skillset install --category '^coding-python$'

{_EXIT_STATUS}
"""

_PROFILES_OVERVIEW_EPILOG = """\
--name is a Python regular expression matched with re.search (unanchored).
Repeated --name filters combine with OR.

Examples:
  skillset profiles overview
  skillset profiles overview --name '^source-code$' --json
"""

_PROFILES_INSTALL_EPILOG = f"""\
Renders the profile to <target>/AGENTS.md. --name must match exactly one
profile and --target must be an existing directory.

An existing AGENTS.md is a collision and stops the install unless one of:
  --merge      insert the profile block, or update it in place
  --overwrite  replace the whole file

Required skills are checked in <skills-target>/skills; --with-skills installs
missing ones. Skills target: --skills-target, else $SKILLSET_TARGET_DIR,
else ~/.agents.

Examples:
  skillset profiles install --name '^source-code$' --target ./src --dry-run
  skillset profiles install --name '^test$' --target ./tests --merge --with-skills

{_EXIT_STATUS}
"""

_MISSING_COMMAND = "the following arguments are required: command"


class ArgumentParser(argparse.ArgumentParser):
    """Argument parser that maps usage errors to the documented exit status."""

    def error(self, message: str) -> NoReturn:
        """Raise a usage error instead of terminating inside argparse."""
        if message == _MISSING_COMMAND:
            raise UsageError(message, self.format_help())
        raise UsageError(message, self.format_usage())


def repository_root() -> Path:
    """Return the repository root containing the support directory."""
    candidates = (Path.cwd(), Path(__file__).resolve().parents[3])
    for candidate in candidates:
        if all(
            (candidate / name).exists()
            for name in (SKILLS_SOURCE_DIR, REFERENCES_SOURCE_DIR)
        ):
            return candidate
    raise SkillsetError("cannot locate a skill set repository")


def _target_path(value: str) -> Path:
    if not value:
        raise argparse.ArgumentTypeError("target must not be empty")
    return Path(value)


def build_parser() -> ArgumentParser:
    """Build the public command-line parser."""
    formatter = argparse.RawDescriptionHelpFormatter
    parser = ArgumentParser(
        prog="skillset",
        description="Maintain and install the locked skill set and profiles.",
        epilog=_TOP_EPILOG,
        formatter_class=formatter,
    )
    subparsers = parser.add_subparsers(dest="command", metavar="command", required=True)

    lock_parser = subparsers.add_parser(
        "lock", help="Generate or validate the committed lock file."
    )
    version_group = lock_parser.add_mutually_exclusive_group()
    version_group.add_argument(
        "--version",
        metavar="X.Y.Z",
        help="Write the lock with this skill set version.",
    )
    version_group.add_argument(
        "--bump",
        choices=("major", "minor", "patch"),
        help="Increment the current skill set version before writing.",
    )
    lock_parser.add_argument(
        "--check",
        action="store_true",
        help="Verify the lock without writing; excludes --version and --bump.",
    )

    overview_parser = subparsers.add_parser(
        "overview",
        help="Show locked skill bundles.",
        description="Show locked skill bundles.",
        epilog=_OVERVIEW_EPILOG,
        formatter_class=formatter,
    )
    install_parser = subparsers.add_parser(
        "install",
        help="Install locked skill bundles.",
        description="Install locked skill bundles.",
        epilog=_INSTALL_EPILOG,
        formatter_class=formatter,
    )
    for command_parser in (overview_parser, install_parser):
        for option, field in (("--name", "name"), ("--category", "category")):
            command_parser.add_argument(
                option,
                action="append",
                default=[],
                metavar="REGEX",
                help=(
                    "Select skills whose category or domain matches REGEX. Repeatable."
                    if field == "category"
                    else f"Select skills whose {field} matches REGEX. Repeatable."
                ),
            )
    overview_parser.add_argument(
        "--json", action="store_true", help="Print stable JSON to stdout."
    )
    install_parser.add_argument(
        "--target",
        type=_target_path,
        metavar="DIR",
        help="Install root (default: $SKILLSET_TARGET_DIR or ~/.agents).",
    )
    install_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show planned actions without writing.",
    )
    install_parser.add_argument(
        "--force",
        action="store_true",
        help=(
            "Replace existing selected skills, including their references, "
            "and remove a legacy shared references directory."
        ),
    )

    subparsers.add_parser("validate", help="Validate source metadata and the lock.")
    subparsers.add_parser("validate-links", help="Validate local Markdown links.")
    _add_profiles_parser(subparsers, formatter)
    return parser


def _add_profiles_parser(
    subparsers: argparse._SubParsersAction[ArgumentParser],
    formatter: type[argparse.HelpFormatter],
) -> None:
    profiles_parser = subparsers.add_parser(
        "profiles",
        help="Show or install AGENTS.md profiles.",
        description="Show or install AGENTS.md profiles.",
    )
    profile_commands = profiles_parser.add_subparsers(
        dest="profiles_command", metavar="command", required=True
    )
    overview_parser = profile_commands.add_parser(
        "overview",
        help="Show locked profiles.",
        description="Show locked profiles.",
        epilog=_PROFILES_OVERVIEW_EPILOG,
        formatter_class=formatter,
    )
    overview_parser.add_argument(
        "--name",
        action="append",
        default=[],
        metavar="REGEX",
        help="Select profiles whose name matches REGEX. Repeatable.",
    )
    overview_parser.add_argument(
        "--json", action="store_true", help="Print stable JSON to stdout."
    )

    install_parser = profile_commands.add_parser(
        "install",
        help="Install one profile as AGENTS.md.",
        description="Install one locked profile as <target>/AGENTS.md.",
        epilog=_PROFILES_INSTALL_EPILOG,
        formatter_class=formatter,
    )
    install_parser.add_argument(
        "--name",
        action="append",
        required=True,
        metavar="REGEX",
        help="Select the profile whose name matches REGEX.",
    )
    install_parser.add_argument(
        "--target",
        type=_target_path,
        required=True,
        metavar="DIR",
        help="Existing directory that receives AGENTS.md.",
    )
    collision_group = install_parser.add_mutually_exclusive_group()
    collision_group.add_argument(
        "--merge",
        action="store_true",
        help="Insert or update the profile block in an existing AGENTS.md.",
    )
    collision_group.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace an existing AGENTS.md.",
    )
    install_parser.add_argument(
        "--with-skills",
        action="store_true",
        help="Also install the profile's required skills; existing ones are kept.",
    )
    install_parser.add_argument(
        "--skills-target",
        type=_target_path,
        metavar="DIR",
        help="Skill install root (default: $SKILLSET_TARGET_DIR or ~/.agents).",
    )
    install_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show planned actions without writing.",
    )


def normalize_legacy_args(arguments: Sequence[str]) -> list[str]:
    """Map option-only invocation to the legacy default install command."""
    normalized = list(arguments)
    if normalized and (
        normalized[0].startswith("-") and normalized[0] not in {"-h", "--help"}
    ):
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
    if namespace.command == "profiles":
        from .profiles import (
            run_profiles_install_command,
            run_profiles_overview_command,
        )

        if namespace.profiles_command == "overview":
            return run_profiles_overview_command(root, namespace)
        return run_profiles_install_command(root, namespace)

    from .markdown_links import run_validate_links_command

    return run_validate_links_command(root)


def main(arguments: Sequence[str] | None = None) -> int:
    """Run the CLI, rendering expected failures as concise diagnostics."""
    cli_arguments = sys.argv[1:] if arguments is None else list(arguments)
    try:
        return run(cli_arguments)
    except UsageError as error:
        if error.help_text:
            print(error.help_text, end="", file=sys.stderr)
        print(f"error: {error}", file=sys.stderr)
        return 2
    except SkillsetError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
