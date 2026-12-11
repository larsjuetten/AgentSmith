"""Inspect and install skill bundles from the committed lock file."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from re import Pattern

from .catalog import digest
from .errors import SkillsetError, UsageError
from .lockfile import load_lock, validate_lock
from .models import Lock, LockedSkill
from .output import create_console, field, message
from .preview import preview_copy, preview_removals


def compile_filters(expressions: list[str]) -> tuple[Pattern[str], ...]:
    """Compile non-empty filter expressions as Python regular expressions."""
    filters: list[Pattern[str]] = []
    for expression in expressions:
        if not expression:
            raise UsageError("filter expressions must not be empty")
        try:
            filters.append(re.compile(expression))
        except re.error as error:
            raise UsageError(f"invalid Python regular expression: {expression}") from error
    return tuple(filters)


def select_skills(lock: Lock, name_expressions: list[str], category_expressions: list[str]) -> tuple[LockedSkill, ...]:
    """Select skills by name and category or domain filter expressions."""
    name_filters = compile_filters(name_expressions)
    category_filters = compile_filters(category_expressions)

    def matches(value: str, filters: tuple[Pattern[str], ...]) -> bool:
        return not filters or any(expression.search(value) for expression in filters)

    selected = tuple(
        skill
        for skill in lock.skills
        if matches(skill.name, name_filters)
        and (
            not category_filters
            or any(
                matches(value, category_filters)
                for value in (*skill.categories, *skill.script_categories, *skill.domains)
            )
        )
    )
    if not selected:
        raise SkillsetError("no locked skills match the supplied filters")
    return selected


def overview(lock: Lock, selected: tuple[LockedSkill, ...]) -> dict[str, object]:
    """Build the stable machine-readable overview projection."""
    categories = [
        {
            "name": category,
            "skills": [skill.name for skill in selected if category in skill.categories],
        }
        for category in lock.categories
    ]
    return {
        "lockVersion": lock.lock_version,
        "skillsetVersion": lock.skillset_version,
        "status": "current",
        "categories": [category for category in categories if category["skills"]],
        "skills": [
            {
                "name": skill.name,
                "version": skill.version,
                "description": skill.description,
                "domains": list(skill.domains),
                "categories": list(skill.categories),
                "scriptCategories": list(skill.script_categories),
                "references": [reference.target for reference in skill.references],
            }
            for skill in selected
        ],
    }


def show_skills(lock: Lock, selected: tuple[LockedSkill, ...]) -> None:
    """Print the human-readable skill set header, categories, and skills."""
    console = create_console(highlight=False)
    console.print(f"[bold blue]Skill set[/bold blue]: [green]{lock.skillset_version}[/] ([cyan]current[/])")
    console.print("\n[bold blue]Categories[/bold blue]:")
    for category in lock.categories:
        names = [skill.name for skill in selected if category in skill.categories]
        if names:
            console.print(f"  [yellow]{category}[/]: {', '.join(names)}")

    console.print("\n[bold blue]Skills[/bold blue]:")
    for skill in selected:
        references = ", ".join(reference.target for reference in skill.references)
        console.print(f"  [bold green]{skill.name}[/] [cyan]{skill.version}[/]")
        console.print(f"    [bold magenta]categories[/bold magenta]: {', '.join(skill.categories)}")
        console.print(f"    [bold magenta]script categories[/bold magenta]: {', '.join(skill.script_categories)}")
        console.print(f"    [bold magenta]domains[/bold magenta]: {', '.join(skill.domains)}")
        console.print(f"    [bold magenta]references[/bold magenta]: {references}")
        console.print(f"    {skill.description}", markup=False)


def verify_source(root: Path, source: str, expected_digest: str) -> Path:
    path = root / source
    if not path.is_file():
        raise SkillsetError(f"locked source is missing: {source}")
    if digest(path) != expected_digest:
        raise SkillsetError(f"digest mismatch for locked source: {source}")
    return path


def verify_selected_sources(root: Path, selected: tuple[LockedSkill, ...]) -> None:
    """Verify all selected source files against their locked digests."""
    for skill in selected:
        for source_file in (*skill.files, *skill.references):
            verify_source(root, source_file.source, source_file.digest)


def _stage_skill(root: Path, skill: LockedSkill, staging: Path) -> None:
    for source_file in (*skill.files, *skill.references):
        source = verify_source(root, source_file.source, source_file.digest)
        destination = staging / source_file.target
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


def _install_skill(
    root: Path,
    skill: LockedSkill,
    skills_target: Path,
    *,
    dry_run: bool,
    force: bool,
    content: bool = False,
    diff: bool = False,
) -> None:
    destination = skills_target / skill.name
    if destination.is_symlink():
        raise SkillsetError(f"skill target must not be a symlink: {destination}")
    if destination.exists() and not force:
        message(f"skip  {skill.name} (exists; use --force to replace)", style="yellow")
        return
    if dry_run:
        message(f"would install {skill.name} -> {destination}", style="cyan")
        keep = frozenset(destination / file.target for file in (*skill.files, *skill.references))
        for file in (*skill.files, *skill.references):
            source = verify_source(root, file.source, file.digest)
            preview_copy(source, destination / file.target, content=content, diff=diff)
        if destination.is_dir():
            preview_removals(destination, keep=keep, diff=diff)
        return

    skills_target.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{skill.name}.tmp.", dir=skills_target))
    backup = skills_target / f".{skill.name}.backup.{os.getpid()}"
    try:
        _stage_skill(root, skill, staging)
        if destination.exists():
            destination.replace(backup)
            try:
                staging.replace(destination)
            except OSError:
                backup.replace(destination)
                raise
            shutil.rmtree(backup)
        else:
            staging.replace(destination)
    except OSError as error:
        raise SkillsetError(f"cannot install {skill.name}: {error}") from error
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    message(f"install {skill.name} -> {destination}", style="green")


def _remove_legacy_references(target: Path, *, dry_run: bool, force: bool, diff: bool = False) -> None:
    if not target.exists() and not target.is_symlink():
        return
    if target.is_symlink() or not target.is_dir():
        raise SkillsetError(f"legacy references target is not a regular directory: {target}")
    if not force:
        message(f"skip  legacy references -> {target} (use --force to remove)", style="yellow")
        return
    if dry_run:
        message(f"would remove legacy references -> {target}", style="yellow")
        preview_removals(target, diff=diff)
        return
    try:
        shutil.rmtree(target)
    except OSError as error:
        raise SkillsetError(f"cannot remove legacy references: {error}") from error
    message(f"remove legacy references -> {target}", style="yellow")


def run_overview_command(root: Path, namespace: argparse.Namespace) -> int:
    """Validate, filter, and display the committed lock."""
    lock_path = root / "skillset.lock"
    validate_lock(root, lock_path)
    lock = load_lock(lock_path)
    selected = select_skills(lock, namespace.name, namespace.category)
    if namespace.json:
        print(json.dumps(overview(lock, selected), indent=2, ensure_ascii=False))
    else:
        show_skills(lock, selected)
    return 0


def default_target() -> Path:
    """Return $SKILLSET_TARGET_DIR or ~/.agents."""
    configured = os.environ.get("SKILLSET_TARGET_DIR")
    return Path(configured) if configured else Path.home() / ".agents"


def install_skills(
    root: Path,
    selected: tuple[LockedSkill, ...],
    target: Path,
    *,
    dry_run: bool,
    force: bool,
    content: bool = False,
    diff: bool = False,
) -> None:
    """Install selected locked skills below <target>/skills."""
    for skill in selected:
        _install_skill(
            root,
            skill,
            target / "skills",
            dry_run=dry_run,
            force=force,
            content=content,
            diff=diff,
        )


def run_install_command(root: Path, namespace: argparse.Namespace) -> int:
    """Validate and install selected locked skill bundles."""
    lock_path = root / "skillset.lock"
    validate_lock(root, lock_path)
    lock = load_lock(lock_path)
    selected = select_skills(lock, namespace.name, namespace.category)
    target = namespace.target or default_target()
    verify_selected_sources(root, selected)
    if namespace.dry_run:
        field("Skill set", lock.skillset_version)
        field("Target", str(target))
        field("Mode", "dry-run")
    _remove_legacy_references(
        target / "references",
        dry_run=namespace.dry_run,
        force=namespace.force,
        diff=namespace.diff,
    )
    install_skills(
        root,
        selected,
        target,
        dry_run=namespace.dry_run,
        force=namespace.force,
        content=namespace.content,
        diff=namespace.diff,
    )
    return 0
