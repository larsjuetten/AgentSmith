"""Inspect and install AGENTS.md profiles from the committed lock file."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

from .catalog import PROFILE_TARGET_FILE, SKILL_BLOCK_END, SKILL_BLOCK_START
from .errors import SkillsetError
from .installer import (
    compile_filters,
    default_target,
    install_skills,
    overview,
    select_skills,
    show_skills,
    verify_selected_sources,
    verify_source,
)
from .lockfile import load_lock, validate_lock
from .models import Lock, LockedProfile

PROFILE_BLOCK_START = re.compile(
    r"^<!-- BEGIN SKILLSET PROFILE ([a-z0-9]+(?:-[a-z0-9]+)*)(?: [^\n]*)? -->$"
)


def _profile_block_end(name: str) -> str:
    return f"<!-- END SKILLSET PROFILE {name} -->"


def _load_current_lock(root: Path) -> Lock:
    lock_path = root / "skillset.lock"
    validate_lock(root, lock_path)
    return load_lock(lock_path)


def select_profiles(
    lock: Lock, name_expressions: list[str], skill_expressions: list[str]
) -> tuple[LockedProfile, ...]:
    """Select profiles by name and required-skill filter expressions."""
    name_filters = compile_filters(name_expressions)
    skill_filters = compile_filters(skill_expressions)
    selected = tuple(
        profile
        for profile in lock.profiles
        if (
            not name_filters
            or any(expression.search(profile.name) for expression in name_filters)
        )
        and (
            not skill_filters
            or any(
                expression.search(skill)
                for skill in profile.skills
                for expression in skill_filters
            )
        )
    )
    if not selected:
        raise SkillsetError("no locked profiles match the supplied filters")
    return selected


def select_profile(
    lock: Lock, name_expressions: list[str], skill_expressions: list[str]
) -> LockedProfile:
    """Select exactly one profile by name and required-skill expressions."""
    selected = select_profiles(lock, name_expressions, skill_expressions)
    if len(selected) > 1:
        names = ", ".join(profile.name for profile in selected)
        raise SkillsetError(f"filters must match exactly one profile; matched: {names}")
    return selected[0]


def _strip_frontmatter(text: str) -> list[str]:
    lines = text.splitlines()
    closing_index = lines.index("---", 1)
    body = lines[closing_index + 1 :]
    while body and not body[0].strip():
        body.pop(0)
    while body and not body[-1].strip():
        body.pop()
    return body


def render_profile(root: Path, lock: Lock, profile: LockedProfile) -> str:
    """Render the installable profile block without a trailing newline."""
    source = verify_source(root, profile.source, profile.digest)
    descriptions = {skill.name: skill.description for skill in lock.skills}
    skill_lines = [f"- `{name}`: {descriptions[name]}" for name in profile.skills]
    rendered: list[str] = [
        f"<!-- BEGIN SKILLSET PROFILE {profile.name} version={profile.version} "
        f"skillset={lock.skillset_version} -->",
        "",
    ]
    in_skill_block = False
    for line in _strip_frontmatter(source.read_text(encoding="utf-8")):
        if line == SKILL_BLOCK_START:
            in_skill_block = True
            rendered.extend((line, "", *skill_lines, "", SKILL_BLOCK_END))
            continue
        if line == SKILL_BLOCK_END:
            in_skill_block = False
            continue
        if not in_skill_block:
            rendered.append(line)
    rendered.extend(("", _profile_block_end(profile.name)))
    return "\n".join(rendered)


def merge_profile_block(existing: str, name: str, block: str) -> str:
    """Replace the named profile block in place or append it."""
    lines = existing.splitlines()
    starts = [
        index
        for index, line in enumerate(lines)
        if (match := PROFILE_BLOCK_START.match(line)) and match.group(1) == name
    ]
    ends = [
        index for index, line in enumerate(lines) if line == _profile_block_end(name)
    ]
    if not starts and not ends:
        prefix = existing.rstrip()
        return f"{prefix}\n\n{block}\n" if prefix else f"{block}\n"
    if len(starts) != 1 or len(ends) != 1 or starts[0] > ends[0]:
        raise SkillsetError(f"malformed or duplicate profile block for '{name}'")
    merged = [*lines[: starts[0]], *block.splitlines(), *lines[ends[0] + 1 :]]
    return "\n".join(merged) + "\n"


def _write_atomic(path: Path, content: str) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", dir=path.parent, text=True
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(content)
        if path.exists():
            shutil.copymode(path, temporary_path)
        else:
            temporary_path.chmod(0o644)
        temporary_path.replace(path)
    except OSError as error:
        raise SkillsetError(f"cannot write {path}: {error}") from error
    finally:
        temporary_path.unlink(missing_ok=True)


def profiles_overview(selected: tuple[LockedProfile, ...]) -> list[dict[str, object]]:
    """Build the stable machine-readable profile projection."""
    return [
        {
            "name": profile.name,
            "version": profile.version,
            "description": profile.description,
            "skills": list(profile.skills),
        }
        for profile in selected
    ]


def _show_human(
    lock: Lock, selected: tuple[LockedProfile, ...], *, header: bool = True
) -> None:
    if header:
        print(f"Skill set: {lock.skillset_version} (current)")
    print("\nProfiles:")
    for profile in selected:
        print(f"  {profile.name} {profile.version}")
        print(f"    skills: {', '.join(profile.skills)}")
        print(f"    {profile.description}")


def run_profiles_overview_command(root: Path, namespace: argparse.Namespace) -> int:
    """Validate, filter, and display locked profiles."""
    lock = _load_current_lock(root)
    selected = select_profiles(lock, namespace.name, namespace.skill)
    if namespace.json:
        value = {
            "lockVersion": lock.lock_version,
            "skillsetVersion": lock.skillset_version,
            "status": "current",
            "profiles": profiles_overview(selected),
        }
        print(json.dumps(value, indent=2, ensure_ascii=False))
    else:
        _show_human(lock, selected)
    return 0


def run_full_overview_command(root: Path, namespace: argparse.Namespace) -> int:
    """Validate and display all locked skills and profiles."""
    lock = _load_current_lock(root)
    skills = select_skills(lock, [], [])
    if namespace.all_json:
        value = {**overview(lock, skills), "profiles": profiles_overview(lock.profiles)}
        print(json.dumps(value, indent=2, ensure_ascii=False))
    else:
        show_skills(lock, skills)
        _show_human(lock, lock.profiles, header=False)
    return 0


def run_profiles_install_command(root: Path, namespace: argparse.Namespace) -> int:
    """Install one locked profile as <target>/AGENTS.md."""
    lock = _load_current_lock(root)
    profile = select_profile(lock, namespace.name, namespace.skill)
    target: Path = namespace.target
    if target.is_symlink() or not target.is_dir():
        raise SkillsetError(f"profile target must be an existing directory: {target}")
    destination = target / PROFILE_TARGET_FILE
    if destination.is_symlink():
        raise SkillsetError(f"profile destination must not be a symlink: {destination}")
    exists = destination.exists()
    if exists and not destination.is_file():
        raise SkillsetError(f"profile destination is not a regular file: {destination}")
    if exists and not (namespace.merge or namespace.overwrite):
        raise SkillsetError(
            f"{destination} already exists; rerun with --merge to insert or update "
            f"the '{profile.name}' profile block, or --overwrite to replace the file"
        )

    block = render_profile(root, lock, profile)
    if exists and namespace.merge:
        action = "merge"
        content = merge_profile_block(
            destination.read_text(encoding="utf-8"), profile.name, block
        )
    else:
        action = "overwrite" if exists else "create"
        content = f"{block}\n"

    skills_target = namespace.skills_target or default_target()
    required = tuple(skill for skill in lock.skills if skill.name in profile.skills)
    if namespace.dry_run:
        print(f"Skill set: {lock.skillset_version}")
        print(f"Profile:   {profile.name} {profile.version}")
        print(f"Target:    {destination}")
        print("Mode:      dry-run")
    if namespace.with_skills:
        verify_selected_sources(root, required)
        install_skills(
            root, required, skills_target, dry_run=namespace.dry_run, force=False
        )
    else:
        missing = [
            skill.name
            for skill in required
            if not (skills_target / "skills" / skill.name / "SKILL.md").is_file()
        ]
        if missing:
            print(
                f"warning: required skill(s) not installed in "
                f"{skills_target / 'skills'}: {', '.join(missing)} "
                "(use --with-skills to install them)",
                file=sys.stderr,
            )

    if namespace.dry_run:
        print(f"would {action} profile {profile.name} -> {destination}")
        return 0
    _write_atomic(destination, content)
    print(f"{action} profile {profile.name} -> {destination}")
    return 0
