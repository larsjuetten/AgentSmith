"""Inspect and install AGENTS.md profiles from the committed lock file."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from markdown_it import MarkdownIt

from .catalog import PROFILE_TARGET_FILE
from .errors import SkillsetError
from .installer import (
    compile_filters,
    default_target,
    install_skills,
    overview,
    select_skills,
    show_skills,
    verify_selected_sources,
)
from .lockfile import load_lock, validate_lock
from .models import Lock, LockedProfile
from .output import create_console, field, message
from .preview import preview_file
from .profile_rendering import render_profiles

_MERGE_BEGIN = "<!-- BEGIN SKILLSET PROFILES -->"
_MERGE_END = "<!-- END SKILLSET PROFILES -->"


def _merge_document(path: Path, content: str) -> str:
    if _MERGE_BEGIN in content or _MERGE_END in content:
        raise SkillsetError("rendered profiles contain reserved merge markers")
    try:
        existing = path.read_bytes().decode("utf-8") if path.exists() else ""
    except (OSError, UnicodeDecodeError) as error:
        raise SkillsetError(f"cannot read {path} for merge: {error}") from error

    body = content.rstrip("\n")
    block = f"{_MERGE_BEGIN}\n{body}\n{_MERGE_END}"
    if _MERGE_BEGIN not in existing and _MERGE_END not in existing:
        separator = "" if not existing or existing.endswith("\n\n") else "\n" if existing.endswith("\n") else "\n\n"
        return f"{existing}{separator}{block}\n"

    begin = re.search(rf"(?m)^{re.escape(_MERGE_BEGIN)}(?=\r?$)", existing)
    end = re.search(rf"(?m)^{re.escape(_MERGE_END)}(?=\r?$)", existing)
    if (
        existing.count(_MERGE_BEGIN) != 1
        or existing.count(_MERGE_END) != 1
        or begin is None
        or end is None
        or begin.end() >= end.start()
    ):
        raise SkillsetError(f"{path}: malformed merge markers; expected one ordered pair on separate lines")
    comment_lines = {
        token.map[0]
        for token in MarkdownIt("commonmark").parse(existing)
        if token.type == "html_block" and token.level == 0 and token.map is not None
    }
    if any(existing.count("\n", 0, marker.start()) not in comment_lines for marker in (begin, end)):
        raise SkillsetError(f"{path}: merge markers must be top-level HTML comments, not code examples")
    return existing[: begin.start()] + block + existing[end.end() :]


def _load_current_lock(root: Path) -> Lock:
    lock_path = root / "skillset.lock"
    validate_lock(root, lock_path)
    return load_lock(lock_path)


def select_profiles(lock: Lock, name_expressions: list[str], skill_expressions: list[str]) -> tuple[LockedProfile, ...]:
    """Select profiles by name and required-skill filter expressions."""
    name_filters = compile_filters(name_expressions)
    skill_filters = compile_filters(skill_expressions)
    selected = tuple(
        profile
        for profile in lock.profiles
        if (not name_filters or any(expression.search(profile.name) for expression in name_filters))
        and (
            not skill_filters
            or any(expression.search(skill) for skill in profile.skills for expression in skill_filters)
        )
    )
    if not selected:
        raise SkillsetError("no locked profiles match the supplied filters")
    return selected


def _write_atomic(path: Path, content: str) -> None:
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent, text=True)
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


def _show_human(lock: Lock, selected: tuple[LockedProfile, ...], *, header: bool = True) -> None:
    console = create_console(highlight=False)
    if header:
        console.print(f"[bold blue]Skill set[/bold blue]: [green]{lock.skillset_version}[/] ([cyan]current[/])")
    console.print("\n[bold blue]Profiles[/bold blue]:")
    for profile in selected:
        console.print(f"  [bold green]{profile.name}[/] [cyan]{profile.version}[/]")
        console.print(f"    [bold magenta]skills[/]: {', '.join(profile.skills)}")
        console.print(f"    {profile.description}", markup=False)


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
    """Install matching locked profiles as one templated <target>/AGENTS.md."""
    lock = _load_current_lock(root)
    selected = select_profiles(lock, namespace.name, namespace.skill)
    target: Path = namespace.target
    if target.is_symlink() or not target.is_dir():
        raise SkillsetError(f"profile target must be an existing directory: {target}")
    destination = target / PROFILE_TARGET_FILE
    if destination.is_symlink():
        raise SkillsetError(f"profile destination must not be a symlink: {destination}")
    exists = destination.exists()
    if exists and not destination.is_file():
        raise SkillsetError(f"profile destination is not a regular file: {destination}")
    if exists and not namespace.overwrite and not namespace.merge and not namespace.dry_run:
        raise SkillsetError(
            f"{destination} already exists; rerun with --overwrite to replace the entire file "
            "or --merge to preserve existing content"
        )

    document = render_profiles(root, lock, selected, parallel_skills=namespace.parallel_skills)
    content = _merge_document(destination, document.content) if namespace.merge else document.content
    action = "merge" if namespace.merge and exists else "overwrite" if exists else "create"
    profile_names = ", ".join(profile.name for profile in selected)

    skills_target = namespace.skills_target or default_target()
    required = document.skills
    field("Skill set", lock.skillset_version)
    field("Profiles", profile_names)
    field("Template", document.template.source)
    field("Skills", ", ".join(skill.name for skill in required))
    field("Parallel", "enabled" if namespace.parallel_skills else "disabled")
    field("Target", str(destination))
    if namespace.dry_run:
        field("Mode", "dry-run")
    if namespace.with_skills:
        verify_selected_sources(root, required)
        install_skills(
            root,
            required,
            skills_target,
            dry_run=namespace.dry_run,
            force=False,
            content=namespace.content,
            diff=namespace.diff,
        )
    else:
        missing = [
            skill.name for skill in required if not (skills_target / "skills" / skill.name / "SKILL.md").is_file()
        ]
        if missing:
            message(
                f"warning: required skill(s) not installed in "
                f"{skills_target / 'skills'}: {', '.join(missing)} "
                "(use --with-skills to install them)",
                style="yellow",
                stderr=True,
            )

    if namespace.dry_run:
        message(f"would {action} profiles {profile_names} -> {destination}", style="cyan")
        preview_file(
            destination,
            content.encode("utf-8"),
            content=namespace.content,
            diff=namespace.diff,
        )
        return 0
    _write_atomic(destination, content)
    message(f"{action} profiles {profile_names} -> {destination}", style="green")
    return 0
