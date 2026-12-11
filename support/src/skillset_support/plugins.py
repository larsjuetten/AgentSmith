"""Render locked skills into one Agent Plugins package per domain."""

from __future__ import annotations

import argparse
import json
import os
import posixpath
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .catalog import ALLOWED_DOMAINS
from .errors import SkillsetError
from .frontmatter import parse_frontmatter
from .installer import compile_filters, verify_source
from .lockfile import load_lock, validate_lock
from .markdown_links import EXTERNAL_SCHEMES, LINK, normalize_target
from .models import Lock, LockedSkill
from .output import message

PLUGIN_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
PLUGIN_NAME = re.compile(r"(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?")
PORTABLE_SKILL_NAME = re.compile(r"(?!.*--)[a-z0-9](?:[a-z0-9-]*[a-z0-9])?")
DEFAULT_OUTPUT = Path("skills")
RENDER_MARKER = ".skillset-render"
_PORTABLE_TOP_KEYS = ("license", "compatibility", "allowed-tools")
_PORTABLE_METADATA_KEYS = ("version", "domain", "reference-categories", "script-categories", "related-skills")
_MAX_DESCRIPTION = 1024
_MAX_COMPATIBILITY = 500


def group_by_domain(lock: Lock, domain_expressions: list[str]) -> dict[str, tuple[LockedSkill, ...]]:
    """Return the locked skills of each selected domain, without duplicate packages."""
    unclassified = [skill.name for skill in lock.skills if not skill.domains]
    if unclassified:
        raise SkillsetError(f"skills without a domain cannot be packaged: {', '.join(unclassified)}")
    multiple = [skill.name for skill in lock.skills if len(skill.domains) > 1]
    if multiple:
        raise SkillsetError(f"skills with multiple domains cannot be packaged: {', '.join(multiple)}")
    filters = compile_filters(domain_expressions)
    packages = {
        domain: tuple(skill for skill in lock.skills if domain in skill.domains)
        for domain in sorted(ALLOWED_DOMAINS)
        if not filters or any(expression.search(domain) for expression in filters)
    }
    packages = {domain: skills for domain, skills in packages.items() if skills}
    if not packages:
        raise SkillsetError("no domain packages match the supplied filters")
    return packages


def plugin_manifest(lock: Lock, domain: str) -> dict[str, object]:
    """Build the Agent Plugins 1.0 manifest of a domain package."""
    if not PLUGIN_NAME.fullmatch(domain) or len(domain) > 64:
        raise SkillsetError(f"invalid plugin name: {domain}")
    return {
        "$schema": PLUGIN_SCHEMA,
        "name": domain,
        "version": lock.skillset_version,
        "description": f"Agent skills for the {domain.replace('-', ' ')} domain.",
        "keywords": ["agent-skills", domain],
    }


def _yaml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def portable_skill_markdown(path: Path, skill: LockedSkill) -> str:
    """Rewrite SKILL.md frontmatter to Agent Skills fields with string-only metadata."""
    metadata = parse_frontmatter(path)
    name = metadata.scalar("name")
    description = metadata.scalar("description")
    compatibility = metadata.scalar("compatibility")
    if not PORTABLE_SKILL_NAME.fullmatch(name) or len(name) > 64 or name != skill.name:
        raise SkillsetError(f"{path}: skill name '{name}' is not portable")
    if not 0 < len(description) <= _MAX_DESCRIPTION:
        raise SkillsetError(f"{path}: description must have 1-{_MAX_DESCRIPTION} characters")
    if len(compatibility) > _MAX_COMPATIBILITY:
        raise SkillsetError(f"{path}: compatibility exceeds {_MAX_COMPATIBILITY} characters")

    lines = ["---", f"name: {_yaml_string(name)}", f"description: {_yaml_string(description)}"]
    lines.extend(f"{key}: {_yaml_string(value)}" for key in _PORTABLE_TOP_KEYS if (value := metadata.scalar(key)))
    lines.append("metadata:")
    for key in _PORTABLE_METADATA_KEYS:
        value = metadata.scalar(key, metadata=True) or ", ".join(metadata.items(key, metadata=True))
        if value:
            lines.append(f"  {key}: {_yaml_string(value)}")
    # argument-hint is client-specific, so the portable copy keeps it as string metadata.
    if hint := metadata.scalar("argument-hint"):
        lines.append(f"  argument-hint: {_yaml_string(hint)}")
    lines.append("---")

    source_lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    closing = next(index for index, line in enumerate(source_lines[1:], start=1) if line.rstrip("\r\n") == "---")
    return "\n".join(lines) + "\n" + "".join(source_lines[closing + 1 :])


@dataclass(frozen=True)
class LocalLink:
    """A local Markdown link and its character span in the document."""

    label: str
    path: str
    start: int
    end: int


def local_links(text: str) -> tuple[LocalLink, ...]:
    """Return local links outside fenced code blocks."""
    links: list[LocalLink] = []
    in_code = False
    offset = 0
    for line in text.splitlines(keepends=True):
        if line.startswith("```"):
            in_code = not in_code
        elif not in_code:
            for match in LINK.finditer(line):
                target = normalize_target(match.group(1))
                link_path = target.split("#", 1)[0]
                if link_path and not target.startswith(EXTERNAL_SCHEMES):
                    label = match.group(0)[1 : match.group(0).index("](")]
                    links.append(LocalLink(label, link_path, offset + match.start(), offset + match.end()))
        offset += len(line)
    return tuple(links)


def unlink_foreign_skills(text: str, location: str, package_skills: frozenset[str]) -> str:
    """Replace links to skills outside the package with their plain link text."""
    for link in reversed(local_links(text)):
        parts = posixpath.normpath(posixpath.join(posixpath.dirname(location), link.path)).split("/")
        if len(parts) > 2 and parts[0] == "skills" and parts[1] not in package_skills:
            text = text[: link.start] + link.label + text[link.end :]
    return text


def broken_package_links(plugin_root: Path) -> tuple[str, ...]:
    """Return local Markdown links that are missing or resolve outside the plugin root."""
    root = plugin_root.resolve()
    errors: list[str] = []
    for path in sorted(plugin_root.rglob("*.md")):
        for link in local_links(path.read_text(encoding="utf-8")):
            resolved = (path.parent / link.path).resolve()
            if not resolved.is_relative_to(root) or not resolved.exists():
                errors.append(f"{path.relative_to(plugin_root)} -> {link.path}")
    return tuple(errors)


def render_package(root: Path, lock: Lock, domain: str, skills: tuple[LockedSkill, ...], target: Path) -> None:
    """Write one domain plugin with its manifest and skills below target."""
    target.mkdir(parents=True)
    manifest = json.dumps(plugin_manifest(lock, domain), indent=2, ensure_ascii=False)
    (target / "plugin.json").write_text(manifest + "\n", encoding="utf-8")
    package_skills = frozenset(skill.name for skill in skills)
    for skill in skills:
        for file in (*skill.files, *skill.references):
            source = verify_source(root, file.source, file.digest)
            location = f"skills/{skill.name}/{file.target}"
            destination = target / location
            destination.parent.mkdir(parents=True, exist_ok=True)
            if file.target == "SKILL.md":
                text = portable_skill_markdown(source, skill)
            elif destination.suffix == ".md":
                text = source.read_text(encoding="utf-8")
            else:
                shutil.copyfile(source, destination)
                shutil.copymode(source, destination)
                continue
            destination.write_text(unlink_foreign_skills(text, location, package_skills), encoding="utf-8")
    errors = broken_package_links(target)
    if errors:
        raise SkillsetError(f"plugin '{domain}' has unresolved links: {'; '.join(errors)}")


def _check_output(output: Path) -> None:
    if output.is_symlink() or (output.exists() and not output.is_dir()):
        raise SkillsetError(f"plugin output must be a regular directory: {output}")
    if output.is_dir() and any(output.iterdir()) and not (output / RENDER_MARKER).is_file():
        raise SkillsetError(f"refusing to replace a directory not created by 'render plugins': {output}")


def render_plugins(root: Path, lock: Lock, packages: dict[str, tuple[LockedSkill, ...]], output: Path) -> None:
    """Render all packages into a staging directory, then replace the output directory."""
    _check_output(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{output.name}.tmp.", dir=output.parent))
    backup = output.parent / f".{output.name}.backup.{os.getpid()}"
    try:
        for domain, skills in packages.items():
            render_package(root, lock, domain, skills, staging / domain)
        (staging / RENDER_MARKER).write_text(f"skillset {lock.skillset_version}\n", encoding="utf-8")
        if output.exists():
            output.replace(backup)
            staging.replace(output)
            shutil.rmtree(backup)
        else:
            staging.replace(output)
    except OSError as error:
        raise SkillsetError(f"cannot render plugins: {error}") from error
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    for domain, skills in packages.items():
        names = ", ".join(skill.name for skill in skills)
        message(f"render {domain} -> {output / domain} ({names})", style="green")


def run_render_command(root: Path, namespace: argparse.Namespace) -> int:
    """Validate the lock and render the selected domain plugins."""
    lock_path = root / "skillset.lock"
    validate_lock(root, lock_path)
    lock = load_lock(lock_path)
    packages = group_by_domain(lock, namespace.domain)
    render_plugins(root, lock, packages, namespace.output or root / DEFAULT_OUTPUT)
    return 0
