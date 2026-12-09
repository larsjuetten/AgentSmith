"""Command-line interface for repository skill set maintenance."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, NoReturn

if TYPE_CHECKING:
    from _typeshed import SupportsWrite

from .catalog import REFERENCES_SOURCE_DIR, SKILLS_SOURCE_DIR
from .errors import SkillsetError, UsageError
from .output import message

_EXIT_STATUS = """\
Exit status:
  0  success
  1  validation or installation failure, including no matching skills
  2  invalid arguments or regular expressions"""

_SKILL_FILTERS = """\
Filters are Python regular expressions matched with re.search (unanchored).
--category also matches a skill's domains. Repeated filters of one kind
combine with OR; --name and --category with AND."""

_PROFILE_FILTERS = """\
Filters are Python regular expressions matched with re.search (unanchored).
--skill matches any of a profile's required skills. Repeated filters of one
kind combine with OR; --name and --skill with AND."""

_TOP_EPILOG = f"""\
Run 'skillset <command> --help' for command options.

{_EXIT_STATUS}
"""

_OVERVIEW_EPILOG = """\
Without a subcommand, shows all locked skills and profiles.

Examples:
  skillset overview --json
  skillset overview skills --category 'coding-(python|golang)'
  skillset overview profiles --skill '^test-engineer$' --json
"""

_OVERVIEW_SKILLS_EPILOG = f"""\
{_SKILL_FILTERS}

Examples:
  skillset overview skills --name '^software-engineer$'
  skillset overview skills --category 'coding-(python|golang)' --json
"""

_OVERVIEW_PROFILES_EPILOG = f"""\
{_PROFILE_FILTERS}

Examples:
  skillset overview profiles --name '^source-code$' --json
  skillset overview profiles --skill '^test-engineer$'
"""

_INSTALL_EPILOG = f"""\
Examples:
  skillset install skills --name '^software-engineer$' --dry-run
  skillset install profiles --name '^test$' --target ./tests --with-skills

{_EXIT_STATUS}
"""

_INSTALL_SKILLS_EPILOG = f"""\
Target: --target, else $SKILLSET_TARGET_DIR, else ~/.agents.
Existing skills are skipped unless --force is set. --force also removes a
legacy shared <target>/references directory.

{_SKILL_FILTERS}

Examples:
  skillset install skills --name '^software-engineer$' --dry-run
  skillset install skills --name '^software-engineer$' --force --dry-run --content --diff
  SKILLSET_TARGET_DIR=/tmp/skills skillset install skills --category '^coding-python$'

{_EXIT_STATUS}
"""

_INSTALL_PROFILES_EPILOG = f"""\
Renders all matching profiles to one <target>/AGENTS.md, using a shared Jinja2
template or identical profile overrides. --target must be an existing directory.

An existing AGENTS.md stops a writing install unless --merge or --overwrite is
supplied. Read-only --dry-run previews do not require either option.
Merge preserves existing text and adds or replaces one managed profile block.
Repeated merges replace that block with the current selection and settings.
Overwrite replaces the ENTIRE file, including user-written content.

--parallel-skills adds coordinated subagent instructions, not runtime agents.
Default: disabled on every install; previous file settings are not inherited.
--no-parallel-skills explicitly selects that default.

Required skills are checked in <skills-target>/skills; --with-skills installs
missing ones. Skills target: --skills-target, else $SKILLSET_TARGET_DIR,
else ~/.agents.

{_PROFILE_FILTERS}

Examples:
  skillset install profiles --name '^source-code$' --target ./src --dry-run
  skillset install profiles --name '^test$' --target ./tests --dry-run --content --diff
  skillset install profiles --name '^source-code$' --target ./src --merge
  skillset install profiles --name '^(source-code|test)$' --target ./src --parallel-skills
  skillset install profiles --name '^test$' --target ./tests --overwrite --with-skills

{_EXIT_STATUS}
"""

_RENDER_PLUGINS_EPILOG = f"""\
Renders one Agent Plugins 1.0 package per domain to <output>/<domain>/, each
with plugin.json and skills/<name>/. A skill with several domains is included
in each matching package. Links to skills outside a package become plain text.
Every locked skill must declare a domain.

The output directory is replaced as a whole. A non-empty directory is only
replaced if a previous render created it.
Output: --output, else <repository>/dist/plugins.

--domain filters are Python regular expressions matched with re.search
(unanchored). Repeated filters combine with OR.

Examples:
  skillset render plugins
  skillset render plugins --domain '^engineering$' --output /tmp/plugins

{_EXIT_STATUS}
"""

_MISSING_COMMAND = "the following arguments are required: command"


class ArgumentParser(argparse.ArgumentParser):
    """Argument parser that maps usage errors to the documented exit status."""

    def print_help(self, file: SupportsWrite[str] | None = None) -> None:
        """Print terminal-styled help without changing its text."""
        if file is not None and file is not sys.stdout and file is not sys.stderr:
            super().print_help(file)
        else:
            message(self.format_help(), style="cyan", stderr=file is sys.stderr, end="")

    def error(self, message: str) -> NoReturn:
        """Raise a usage error instead of terminating inside argparse."""
        if message == _MISSING_COMMAND:
            raise UsageError(message, self.format_help())
        raise UsageError(message, self.format_usage())


def repository_root() -> Path:
    """Return the repository root containing the support directory."""
    candidates = (Path.cwd(), Path(__file__).resolve().parents[3])
    for candidate in candidates:
        if all((candidate / name).exists() for name in (SKILLS_SOURCE_DIR, REFERENCES_SOURCE_DIR)):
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

    lock_parser = subparsers.add_parser("lock", help="Generate or validate the committed lock file.")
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

    _add_overview_parser(subparsers, formatter)
    _add_install_parser(subparsers, formatter)
    _add_render_parser(subparsers, formatter)
    subparsers.add_parser("validate", help="Validate source metadata and the lock.")
    subparsers.add_parser("validate-links", help="Validate local Markdown links.")
    return parser


def _add_filter(parser: argparse.ArgumentParser, option: str, help_text: str) -> None:
    parser.add_argument(option, action="append", default=[], metavar="REGEX", help=help_text)


def _add_skill_filters(parser: argparse.ArgumentParser) -> None:
    _add_filter(parser, "--name", "Select skills whose name matches REGEX. Repeatable.")
    _add_filter(
        parser,
        "--category",
        "Select skills whose category or domain matches REGEX. Repeatable.",
    )


def _add_skill_filter_for_profiles(parser: argparse.ArgumentParser) -> None:
    _add_filter(
        parser,
        "--skill",
        "Select profiles requiring a skill whose name matches REGEX. Repeatable.",
    )


def _add_json(parser: argparse.ArgumentParser, dest: str = "json") -> None:
    parser.add_argument("--json", dest=dest, action="store_true", help="Print stable JSON to stdout.")


def _add_overview_parser(
    subparsers: argparse._SubParsersAction[ArgumentParser],
    formatter: type[argparse.HelpFormatter],
) -> None:
    overview_parser = subparsers.add_parser(
        "overview",
        help="Show locked skills and profiles.",
        description="Show locked skills and profiles.",
        epilog=_OVERVIEW_EPILOG,
        formatter_class=formatter,
    )
    # A shared dest would be reset by the subcommand's --json default.
    _add_json(overview_parser, dest="all_json")
    overview_commands = overview_parser.add_subparsers(dest="overview_command", metavar="command")

    skills_parser = overview_commands.add_parser(
        "skills",
        help="Show locked skill bundles.",
        description="Show locked skill bundles.",
        epilog=_OVERVIEW_SKILLS_EPILOG,
        formatter_class=formatter,
    )
    _add_skill_filters(skills_parser)
    _add_json(skills_parser)

    profiles_parser = overview_commands.add_parser(
        "profiles",
        help="Show locked profiles.",
        description="Show locked profiles.",
        epilog=_OVERVIEW_PROFILES_EPILOG,
        formatter_class=formatter,
    )
    _add_filter(
        profiles_parser,
        "--name",
        "Select profiles whose name matches REGEX. Repeatable.",
    )
    _add_skill_filter_for_profiles(profiles_parser)
    _add_json(profiles_parser)


def _add_dry_run(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show planned actions without writing.",
    )
    parser.add_argument(
        "--content",
        action="store_true",
        help="Show proposed file contents; requires --dry-run.",
    )
    parser.add_argument(
        "--diff",
        "-diff",
        action="store_true",
        help="Show unified diffs against destination files; requires --dry-run.",
    )


def _add_install_parser(
    subparsers: argparse._SubParsersAction[ArgumentParser],
    formatter: type[argparse.HelpFormatter],
) -> None:
    install_parser = subparsers.add_parser(
        "install",
        help="Install locked skills or profiles.",
        description="Install locked skills or profiles.",
        epilog=_INSTALL_EPILOG,
        formatter_class=formatter,
    )
    install_commands = install_parser.add_subparsers(dest="install_command", metavar="command", required=True)

    skills_parser = install_commands.add_parser(
        "skills",
        help="Install locked skill bundles.",
        description="Install locked skill bundles.",
        epilog=_INSTALL_SKILLS_EPILOG,
        formatter_class=formatter,
    )
    _add_skill_filters(skills_parser)
    skills_parser.add_argument(
        "--target",
        type=_target_path,
        metavar="DIR",
        help="Install root (default: $SKILLSET_TARGET_DIR or ~/.agents).",
    )
    _add_dry_run(skills_parser)
    skills_parser.add_argument(
        "--force",
        action="store_true",
        help=(
            "Replace existing selected skills, including their references, "
            "and remove a legacy shared references directory."
        ),
    )

    profiles_parser = install_commands.add_parser(
        "profiles",
        help="Install matching profiles as one AGENTS.md.",
        description="Install matching locked profiles as one templated <target>/AGENTS.md.",
        epilog=_INSTALL_PROFILES_EPILOG,
        formatter_class=formatter,
    )
    profiles_parser.add_argument(
        "--name",
        action="append",
        required=True,
        metavar="REGEX",
        help="Select profiles whose names match REGEX. Repeatable.",
    )
    _add_skill_filter_for_profiles(profiles_parser)
    profiles_parser.add_argument(
        "--target",
        type=_target_path,
        required=True,
        metavar="DIR",
        help="Existing directory that receives AGENTS.md.",
    )
    collision_group = profiles_parser.add_mutually_exclusive_group()
    collision_group.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace the entire existing AGENTS.md, including user-written content.",
    )
    collision_group.add_argument(
        "--merge",
        action="store_true",
        help="Preserve existing text; add or replace one managed block with the selected profiles.",
    )
    parallel_group = profiles_parser.add_mutually_exclusive_group()
    parallel_group.add_argument(
        "--parallel-skills",
        action="store_true",
        help="Instruct coordinated subagents to use relevant skills in parallel.",
    )
    parallel_group.add_argument(
        "--no-parallel-skills",
        dest="parallel_skills",
        action="store_false",
        help="Do not add subagent collaboration instructions (default).",
    )
    profiles_parser.set_defaults(parallel_skills=False)
    profiles_parser.add_argument(
        "--with-skills",
        action="store_true",
        help="Also install all selected profiles' required skills; existing ones are kept.",
    )
    profiles_parser.add_argument(
        "--skills-target",
        type=_target_path,
        metavar="DIR",
        help="Skill install root (default: $SKILLSET_TARGET_DIR or ~/.agents).",
    )
    _add_dry_run(profiles_parser)


def _add_render_parser(
    subparsers: argparse._SubParsersAction[ArgumentParser],
    formatter: type[argparse.HelpFormatter],
) -> None:
    render_parser = subparsers.add_parser(
        "render",
        help="Render locked skills into distributable packages.",
        description="Render locked skills into distributable packages.",
        formatter_class=formatter,
    )
    render_commands = render_parser.add_subparsers(dest="render_command", metavar="command", required=True)
    plugins_parser = render_commands.add_parser(
        "plugins",
        help="Render one Agent Plugins package per domain.",
        description="Render one Agent Plugins package per domain.",
        epilog=_RENDER_PLUGINS_EPILOG,
        formatter_class=formatter,
    )
    _add_filter(plugins_parser, "--domain", "Select domains whose name matches REGEX. Repeatable.")
    plugins_parser.add_argument(
        "--output",
        type=_target_path,
        metavar="DIR",
        help="Output directory (default: <repository>/dist/plugins).",
    )


def run(arguments: Sequence[str], repo_root: Path | None = None) -> int:
    """Run the CLI and return its process exit status."""
    namespace = build_parser().parse_args(arguments)
    if namespace.command == "install" and (namespace.content or namespace.diff) and not namespace.dry_run:
        raise UsageError("--content and --diff require --dry-run")
    root = repo_root or repository_root()

    if namespace.command == "lock":
        from .lockfile import run_lock_command

        return run_lock_command(root, namespace)
    if namespace.command == "overview":
        from .installer import run_overview_command
        from .profiles import run_full_overview_command, run_profiles_overview_command

        if namespace.overview_command is None:
            return run_full_overview_command(root, namespace)
        namespace.json = namespace.json or namespace.all_json
        if namespace.overview_command == "skills":
            return run_overview_command(root, namespace)
        return run_profiles_overview_command(root, namespace)
    if namespace.command == "install":
        from .installer import run_install_command
        from .profiles import run_profiles_install_command

        if namespace.install_command == "skills":
            return run_install_command(root, namespace)
        return run_profiles_install_command(root, namespace)
    if namespace.command == "render":
        from .plugins import run_render_command

        return run_render_command(root, namespace)
    if namespace.command == "validate":
        from .catalog import run_validate_command

        return run_validate_command(root)

    from .markdown_links import run_validate_links_command

    return run_validate_links_command(root)


def main(arguments: Sequence[str] | None = None) -> int:
    """Run the CLI, rendering expected failures as concise diagnostics."""
    cli_arguments = sys.argv[1:] if arguments is None else list(arguments)
    try:
        return run(cli_arguments)
    except UsageError as error:
        if error.help_text:
            message(error.help_text, style="cyan", stderr=True, end="")
        message(f"error: {error}", style="bold red", stderr=True)
        return 2
    except SkillsetError as error:
        message(f"error: {error}", style="bold red", stderr=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
