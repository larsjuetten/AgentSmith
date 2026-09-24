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
from .models import Lock, LockedReference, LockedSkill


def _compile_filters(expressions: list[str]) -> tuple[Pattern[str], ...]:
    filters: list[Pattern[str]] = []
    for expression in expressions:
        if not expression:
            raise UsageError("filter expressions must not be empty")
        try:
            filters.append(re.compile(expression))
        except re.error as error:
            raise UsageError(
                f"invalid Python regular expression: {expression}"
            ) from error
    return tuple(filters)


def select_skills(
    lock: Lock, name_expressions: list[str], category_expressions: list[str]
) -> tuple[LockedSkill, ...]:
    """Select locked skills using OR within and AND across filter dimensions."""
    name_filters = _compile_filters(name_expressions)
    category_filters = _compile_filters(category_expressions)

    def matches(value: str, filters: tuple[Pattern[str], ...]) -> bool:
        return not filters or any(expression.search(value) for expression in filters)

    selected = tuple(
        skill
        for skill in lock.skills
        if matches(skill.name, name_filters)
        and (
            not category_filters
            or any(matches(category, category_filters) for category in skill.categories)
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
            "skills": [
                skill.name for skill in selected if category in skill.categories
            ],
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
                "references": [reference.target for reference in skill.references],
            }
            for skill in selected
        ],
    }


def _show_human(lock: Lock, selected: tuple[LockedSkill, ...]) -> None:
    print(f"Skill set: {lock.skillset_version} (current)")
    print("\nCategories:")
    for category in lock.categories:
        names = [skill.name for skill in selected if category in skill.categories]
        if names:
            print(f"  {category}: {', '.join(names)}")
    print("\nSkills:")
    for skill in selected:
        references = ", ".join(reference.target for reference in skill.references)
        print(f"  {skill.name} {skill.version}")
        print(f"    categories: {', '.join(skill.categories)}")
        print(f"    domains: {', '.join(skill.domains)}")
        print(f"    references: {references}")
        print(f"    {skill.description}")


def _verify_source(root: Path, source: str, expected_digest: str) -> Path:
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
            _verify_source(root, source_file.source, source_file.digest)


def _category_index(category: str, references: tuple[LockedReference, ...]) -> str:
    relevant = [
        reference for reference in references if category in reference.categories
    ]
    title = f"{category.capitalize()} guidance"
    lines = [
        f"# {title}",
        "",
        f"Guidance included for the `{category}` category.",
        "",
    ]
    lines.extend(
        f"- [{reference.name.removesuffix('.md')}](./{Path(reference.target).name})"
        for reference in relevant
    )
    return "\n".join(lines) + "\n"


def _stage_skill(root: Path, skill: LockedSkill, staging: Path) -> None:
    for source_file in skill.files:
        source = _verify_source(root, source_file.source, source_file.digest)
        destination = staging / source_file.target
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


def _stage_references(
    root: Path,
    references: tuple[LockedReference, ...],
    categories: tuple[str, ...],
    staging: Path,
) -> None:
    for reference in references:
        source = _verify_source(root, reference.source, reference.digest)
        destination = staging / Path(reference.target).name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    for category in categories:
        (staging / f"{category}.md").write_text(
            _category_index(category, references), encoding="utf-8"
        )


def _locked_references(lock: Lock) -> tuple[LockedReference, ...]:
    references = {
        (reference.source, reference.target): reference
        for skill in lock.skills
        for reference in skill.references
    }
    return tuple(sorted(references.values(), key=lambda reference: reference.target))


def _install_skill(
    root: Path,
    skill: LockedSkill,
    skills_target: Path,
    *,
    dry_run: bool,
    force: bool,
) -> None:
    destination = skills_target / skill.name
    if destination.is_symlink():
        raise SkillsetError(f"skill target must not be a symlink: {destination}")
    if destination.exists() and not force:
        print(f"skip  {skill.name} (exists; use --force to replace)")
        return
    if dry_run:
        print(f"would install {skill.name} -> {destination}")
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
    print(f"install {skill.name} -> {destination}")


def _install_references(
    root: Path,
    references: tuple[LockedReference, ...],
    categories: tuple[str, ...],
    target: Path,
    *,
    dry_run: bool,
    force: bool,
) -> None:
    if target.exists() and not target.is_dir():
        raise SkillsetError(f"references target is not a directory: {target}")
    if target.is_symlink():
        raise SkillsetError(f"references target must not be a symlink: {target}")
    if target.exists() and not force:
        print(f"skip  references -> {target} (exists; use --force to replace)")
        return
    if dry_run:
        print(f"would install references -> {target}")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".references.tmp.", dir=target.parent))
    backup = target.parent / f".references.backup.{os.getpid()}"
    try:
        _stage_references(root, references, categories, staging)
        if target.exists():
            target.replace(backup)
            try:
                staging.replace(target)
            except OSError:
                if backup.exists():
                    backup.replace(target)
                raise
            if backup.exists():
                shutil.rmtree(backup)
        else:
            staging.replace(target)
    except OSError as error:
        raise SkillsetError(f"cannot install references: {error}") from error
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    print(f"install references -> {target}")


def run_overview_command(root: Path, namespace: argparse.Namespace) -> int:
    """Validate, filter, and display the committed lock."""
    lock_path = root / "skillset.lock"
    validate_lock(root, lock_path)
    lock = load_lock(lock_path)
    selected = select_skills(lock, namespace.name, namespace.category)
    if namespace.json:
        print(json.dumps(overview(lock, selected), indent=2, ensure_ascii=False))
    else:
        _show_human(lock, selected)
    return 0


def run_install_command(root: Path, namespace: argparse.Namespace) -> int:
    """Validate and install selected locked skill bundles."""
    lock_path = root / "skillset.lock"
    validate_lock(root, lock_path)
    lock = load_lock(lock_path)
    selected = select_skills(lock, namespace.name, namespace.category)
    target = namespace.target
    if target is None:
        configured = os.environ.get("SKILLSET_TARGET_DIR")
        target = Path(configured) if configured else Path.home() / ".agents"
    verify_selected_sources(root, selected)
    references = _locked_references(lock)
    if namespace.dry_run:
        print(f"Skill set: {lock.skillset_version}")
        print(f"Target:    {target}")
        print("Mode:      dry-run")
    _install_references(
        root,
        references,
        lock.categories,
        target / "references",
        dry_run=namespace.dry_run,
        force=namespace.force,
    )
    for skill in selected:
        _install_skill(
            root,
            skill,
            target / "skills",
            dry_run=namespace.dry_run,
            force=namespace.force,
        )
    return 0
