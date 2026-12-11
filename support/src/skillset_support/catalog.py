"""Discover and validate source skills and shared references."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from .errors import SkillsetError
from .frontmatter import Frontmatter, parse_frontmatter
from .markdown_headings import promote_profile
from .models import (
    Lock,
    LockedFile,
    LockedProfile,
    LockedReference,
    LockedSkill,
    LockedTemplate,
    Profile,
    Reference,
    Skill,
)
from .output import message

ALLOWED_CATEGORIES = (
    "coding-clean-code",
    "coding-golang",
    "coding-python",
    "coding-shell-scripts",
    "code-reviews",
    "git-commits",
    "gitlab-cli",
    "review-merge-requests",
    "review-technical-documentation",
    "write-markdown",
    "write-technical-documentation",
)
ALLOWED_DOMAINS = (
    "architecture",
    "documentation",
    "engineering",
    "product-management",
    "workflow",
)
ALLOWED_SCRIPT_CATEGORIES = ("gitlab-cli",)
# Frontmatter keys each source document may use. Any other key fails validation, so a
# misspelled or retired key cannot be ignored silently. The optional license,
# compatibility and allowed-tools keys come from the Agent Skills specification.
SKILL_KEYS = frozenset({"name", "description", "argument-hint", "license", "compatibility", "allowed-tools"})
SKILL_METADATA_KEYS = frozenset({"version", "domain", "reference-categories", "script-categories", "related-skills"})
REFERENCE_KEYS = frozenset({"description", "categories"})
PROFILE_KEYS = frozenset({"name", "description"})
PROFILE_METADATA_KEYS = frozenset({"version", "skills"})
SKILLS_SOURCE_DIR = "skills-src"
REFERENCES_SOURCE_DIR = "references-src"
SCRIPTS_SOURCE_DIR = "scripts-src"
PROFILES_SOURCE_DIR = "profiles-src"
# Not AGENTS.md, so agents working in this repository do not load profile sources.
PROFILE_SOURCE_FILE = "PROFILE.md"
PROFILE_TARGET_FILE = "AGENTS.md"
PROFILE_TEMPLATE_FILE = "AGENTS.md.j2"
DEFAULT_PROFILE_TEMPLATE = f"support/src/skillset_support/templates/{PROFILE_TEMPLATE_FILE}"
SKILL_BLOCK_START = "<!-- BEGIN MANAGED SKILL REFERENCES -->"
SKILL_BLOCK_END = "<!-- END MANAGED SKILL REFERENCES -->"
LOCK_VERSION = 3
SEMANTIC_VERSION = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
SKILL_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
CATEGORY_LINK = re.compile(r"\]\(references/(?:[^)]+)?\)")


def _relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _validate_sorted_unique(label: str, values: tuple[str, ...]) -> None:
    if values != tuple(sorted(set(values))):
        raise SkillsetError(f"{label} must be sorted and contain no duplicates")


def _validate_keys(
    path: Path, metadata: Frontmatter, top: frozenset[str], nested: frozenset[str] = frozenset()
) -> None:
    unknown = sorted(metadata.keys() - top)
    unknown += [f"metadata.{key}" for key in sorted(metadata.keys(metadata=True) - nested)]
    if unknown:
        raise SkillsetError(f"{path}: unsupported frontmatter key(s): {', '.join(unknown)}")


def _validate_allowed(label: str, values: tuple[str, ...], allowed: tuple[str, ...]) -> None:
    for value in values:
        if value not in allowed:
            raise SkillsetError(f"{label}: unsupported value '{value}'")


def _validate_category_links(path: Path, categories: tuple[str, ...]) -> None:
    content = path.read_text(encoding="utf-8")
    start = "<!-- BEGIN MANAGED CATEGORY REFERENCES -->"
    end = "<!-- END MANAGED CATEGORY REFERENCES -->"
    if not categories and start not in content and end not in content:
        return
    if start not in content or end not in content:
        raise SkillsetError(f"{path}: missing managed category references section")
    section = content.split(start, 1)[1].split(end, 1)[0]
    actual = len(CATEGORY_LINK.findall(section))
    if actual != len(categories):
        raise SkillsetError(f"{path}: category reference links do not match metadata.reference-categories")


def discover_references(root: Path) -> tuple[Reference, ...]:
    """Discover and validate all reference Markdown files."""
    references: list[Reference] = []
    seen_targets: dict[str, Path] = {}
    for path in sorted((root / REFERENCES_SOURCE_DIR).rglob("*.md")):
        metadata = parse_frontmatter(path)
        _validate_keys(path, metadata, REFERENCE_KEYS)
        description = metadata.scalar("description")
        categories = metadata.items("categories")
        if not description:
            raise SkillsetError(f"{path}: missing description")
        if not categories:
            raise SkillsetError(f"{path}: categories must be a non-empty list")
        _validate_sorted_unique(f"{path}: categories", categories)
        _validate_allowed(f"{path}: categories", categories, ALLOWED_CATEGORIES)
        previous = seen_targets.get(path.name)
        if previous is not None:
            raise SkillsetError(f"reference basename collision for '{path.name}': {path} and {previous}")
        seen_targets[path.name] = path
        references.append(
            Reference(
                path=path,
                source=_relative(path, root),
                name=path.name,
                description=description,
                categories=categories,
            )
        )
    return tuple(references)


def discover_scripts(root: Path) -> dict[str, tuple[Path, ...]]:
    """Discover shared scripts grouped by script category."""
    scripts_root = root / SCRIPTS_SOURCE_DIR
    if not scripts_root.exists() and not scripts_root.is_symlink():
        return {}
    if scripts_root.is_symlink() or not scripts_root.is_dir():
        raise SkillsetError(f"invalid scripts source directory: {scripts_root}")
    scripts: dict[str, tuple[Path, ...]] = {}
    for category in sorted(scripts_root.iterdir()):
        if category.name not in ALLOWED_SCRIPT_CATEGORIES or category.is_symlink() or not category.is_dir():
            raise SkillsetError(f"invalid scripts category directory: {category}")
        paths = tuple(sorted(category.iterdir()))
        for path in paths:
            if path.is_symlink() or not path.is_file():
                raise SkillsetError(f"shared script must be a regular file: {path}")
        scripts[category.name] = paths
    return scripts


def discover_skills(root: Path, reference_names: frozenset[str]) -> tuple[Skill, ...]:
    """Discover and validate all source skill directories."""
    skills_root = root / SKILLS_SOURCE_DIR
    for entry in sorted(skills_root.iterdir()):
        if entry.is_symlink() or not entry.is_dir() or not (entry / "SKILL.md").is_file():
            raise SkillsetError(f"invalid skill entry: {_relative(entry, root)}")

    skills: list[Skill] = []
    seen_names: set[str] = set()
    for path in sorted(skills_root.glob("*/SKILL.md")):
        metadata = parse_frontmatter(path)
        _validate_keys(path, metadata, SKILL_KEYS, SKILL_METADATA_KEYS)
        name = metadata.scalar("name")
        description = metadata.scalar("description")
        version = metadata.scalar("version", metadata=True)
        for key in ("reference-categories", "script-categories", "domain"):
            if key in metadata.metadata_scalars:
                raise SkillsetError(f"{path}: metadata.{key} must be a list")
        categories = metadata.items("reference-categories", metadata=True)
        script_categories = metadata.items("script-categories", metadata=True)
        domains = metadata.items("domain", metadata=True)

        if not SKILL_NAME.fullmatch(name):
            raise SkillsetError(f"{path}: invalid canonical skill name '{name}'")
        if name != path.parent.name:
            message = f"{path}: skill name '{name}' does not match directory '{path.parent.name}'"
            raise SkillsetError(message)
        if name in seen_names:
            raise SkillsetError(f"{path}: duplicate skill name '{name}'")
        seen_names.add(name)
        if not description:
            raise SkillsetError(f"{path}: missing description")
        if not SEMANTIC_VERSION.fullmatch(version):
            raise SkillsetError(f"{path}: invalid semantic version '{version}'")
        _validate_sorted_unique(f"{path}: metadata.reference-categories", categories)
        _validate_sorted_unique(f"{path}: metadata.script-categories", script_categories)
        _validate_sorted_unique(f"{path}: metadata.domain", domains)
        _validate_allowed(f"{path}: metadata.reference-categories", categories, ALLOWED_CATEGORIES)
        _validate_allowed(f"{path}: metadata.script-categories", script_categories, ALLOWED_SCRIPT_CATEGORIES)
        _validate_allowed(f"{path}: metadata.domain", domains, ALLOWED_DOMAINS)

        source_reference_names = {item.name for item in (path.parent / "references").glob("*") if item.exists()}
        collision = sorted(source_reference_names & reference_names)
        if collision:
            message = f"{path}: source file collides with generated reference file 'references/{collision[0]}'"
            raise SkillsetError(message)
        _validate_category_links(path, categories)
        skills.append(
            Skill(
                path=path,
                source=_relative(path, root),
                name=name,
                version=version,
                description=description,
                domains=domains,
                categories=categories,
                script_categories=script_categories,
            )
        )
    return tuple(skills)


def validate_sources(root: Path) -> tuple[tuple[Skill, ...], tuple[Reference, ...]]:
    """Validate and return the complete source catalog."""
    references = discover_references(root)
    discover_scripts(root)
    reference_names = frozenset(reference.name for reference in references)
    return discover_skills(root, reference_names), references


def _validate_skill_block(path: Path) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()
    if lines.count(SKILL_BLOCK_START) != 1 or lines.count(SKILL_BLOCK_END) != 1:
        raise SkillsetError(f"{path}: missing managed skill references section")
    if lines.index(SKILL_BLOCK_START) > lines.index(SKILL_BLOCK_END):
        raise SkillsetError(f"{path}: malformed managed skill references section")


def discover_profiles(root: Path, skill_names: frozenset[str]) -> tuple[Profile, ...]:
    """Discover and validate all source profiles."""
    profiles_root = root / PROFILES_SOURCE_DIR
    if not profiles_root.is_dir():
        return ()
    profiles: list[Profile] = []
    for entry in sorted(profiles_root.iterdir()):
        path = entry / PROFILE_SOURCE_FILE
        if (
            entry.is_symlink()
            or not entry.is_dir()
            or path.is_symlink()
            or not path.is_file()
            or any(item.name not in (PROFILE_SOURCE_FILE, PROFILE_TEMPLATE_FILE) for item in entry.iterdir())
        ):
            raise SkillsetError(f"invalid profile entry: {_relative(entry, root)}")
        metadata = parse_frontmatter(path)
        _validate_keys(path, metadata, PROFILE_KEYS, PROFILE_METADATA_KEYS)
        name = metadata.scalar("name")
        description = metadata.scalar("description")
        version = metadata.scalar("version", metadata=True)
        skills = metadata.items("skills", metadata=True)

        if not SKILL_NAME.fullmatch(name):
            raise SkillsetError(f"{path}: invalid profile name '{name}'")
        if name != entry.name:
            raise SkillsetError(f"{path}: profile name '{name}' does not match directory '{entry.name}'")
        if not description:
            raise SkillsetError(f"{path}: missing description")
        if not SEMANTIC_VERSION.fullmatch(version):
            raise SkillsetError(f"{path}: invalid semantic version '{version}'")
        if not skills:
            raise SkillsetError(f"{path}: metadata.skills must be a non-empty list")
        if len(set(skills)) != len(skills):
            raise SkillsetError(f"{path}: metadata.skills must contain no duplicates")
        _validate_allowed(f"{path}: metadata.skills", skills, tuple(skill_names))
        _validate_skill_block(path)
        promote_profile(path.read_text(encoding="utf-8"), path)
        template = entry / PROFILE_TEMPLATE_FILE
        if template.exists() or template.is_symlink():
            _lock_template(root, template)
        profiles.append(
            Profile(
                path=path,
                source=_relative(path, root),
                name=name,
                version=version,
                description=description,
                skills=skills,
                template=template if template.exists() else None,
            )
        )
    return tuple(profiles)


def digest(path: Path) -> str:
    """Return the SHA-256 digest for a source file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _lock_template(root: Path, path: Path) -> LockedTemplate:
    relative = path.relative_to(root)
    if not path.is_file() or any((root / parent).is_symlink() for parent in (relative, *relative.parents)):
        raise SkillsetError(f"template must be a regular file without symlinks: {relative}")
    return LockedTemplate(source=relative.as_posix(), digest=digest(path))


def build_lock(root: Path, skillset_version: str) -> Lock:
    """Build a deterministic lock snapshot from validated source metadata."""
    if not SEMANTIC_VERSION.fullmatch(skillset_version):
        raise SkillsetError(f"invalid skill set semantic version: {skillset_version}")
    skills, references = validate_sources(root)
    scripts = discover_scripts(root)
    locked_skills: list[LockedSkill] = []
    for skill in skills:
        files = [
            LockedFile(
                source=_relative(path, root),
                target=path.relative_to(skill.path.parent).as_posix(),
                digest=digest(path),
            )
            for path in sorted(item for item in skill.path.parent.rglob("*") if item.is_file())
        ]
        existing_targets = {file.target for file in files}
        for category in skill.script_categories:
            for path in scripts.get(category, ()):
                target = f"scripts/{path.name}"
                local_scripts = skill.path.parent / "scripts"
                local_target = skill.path.parent / target
                if (
                    target in existing_targets
                    or "scripts" in existing_targets
                    or any(item.startswith(f"{target}/") for item in existing_targets)
                    or local_scripts.is_symlink()
                    or local_target.exists()
                    or local_target.is_symlink()
                ):
                    raise SkillsetError(f"{skill.path}: shared script target collision: {target}")
                existing_targets.add(target)
                files.append(LockedFile(source=_relative(path, root), target=target, digest=digest(path)))
        locked_references = tuple(
            LockedReference(
                source=reference.source,
                target=f"references/{reference.name}",
                digest=digest(reference.path),
                name=reference.name,
                categories=reference.categories,
            )
            for reference in references
            if set(skill.categories) & set(reference.categories)
        )
        locked_skills.append(
            LockedSkill(
                name=skill.name,
                version=skill.version,
                description=skill.description,
                source=skill.source,
                domains=skill.domains,
                categories=skill.categories,
                script_categories=skill.script_categories,
                files=tuple(sorted(files, key=lambda item: item.target)),
                references=tuple(sorted(locked_references, key=lambda item: item.target)),
            )
        )
    profiles = discover_profiles(root, frozenset(skill.name for skill in skills))
    return Lock(
        lock_version=LOCK_VERSION,
        skillset_version=skillset_version,
        categories=ALLOWED_CATEGORIES,
        skills=tuple(sorted(locked_skills, key=lambda item: item.name)),
        profiles=tuple(
            LockedProfile(
                name=profile.name,
                version=profile.version,
                description=profile.description,
                source=profile.source,
                digest=digest(profile.path),
                skills=profile.skills,
                template=_lock_template(root, profile.template) if profile.template else None,
            )
            for profile in profiles
        ),
        profile_template=_lock_template(root, root / DEFAULT_PROFILE_TEMPLATE),
    )


def run_validate_command(root: Path) -> int:
    """Validate source metadata and the committed lock."""
    from .lockfile import load_lock, validate_lock

    validate_sources(root)
    validate_lock(root, root / "skillset.lock")
    lock = load_lock(root / "skillset.lock")
    message(
        f"Skill metadata and lock validation passed for {len(lock.skills)} skill(s) "
        f"and {len(lock.profiles)} profile(s).",
        style="green",
    )
    return 0
