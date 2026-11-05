"""Compose verified profiles and skills into one templated Markdown document."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import TypedDict

from jinja2 import StrictUndefined, TemplateError, meta
from jinja2.sandbox import SandboxedEnvironment

from .catalog import SKILL_BLOCK_END, SKILL_BLOCK_START
from .errors import SkillsetError
from .installer import verify_source
from .markdown_headings import headings, promote_profile
from .models import Lock, LockedProfile, LockedSkill, LockedTemplate


class PreparedProfile(TypedDict):
    """Data available to templates for a selected profile."""

    name: str
    version: str
    title: str
    body: str


class PreparedSkill(TypedDict):
    """Data available to templates for a distinct required skill."""

    name: str
    description: str
    profiles: list[str]


@dataclass(frozen=True)
class RenderedProfiles:
    """A fully validated document and its deployment inputs."""

    content: str
    template: LockedTemplate
    skills: tuple[LockedSkill, ...]


def _read_source(root: Path, source: str, expected_digest: str) -> str:
    relative = Path(source)
    if relative.is_absolute() or ".." in relative.parts:
        raise SkillsetError(f"source must be a repository-relative path: {source}")
    if any((root / part).is_symlink() for part in (relative, *relative.parents)):
        raise SkillsetError(f"source must not be a symlink: {source}")
    try:
        return verify_source(root, source, expected_digest).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise SkillsetError(f"cannot read {source}: {error}") from error


def _prepare_profile(root: Path, lock: Lock, profile: LockedProfile) -> PreparedProfile:
    text = _read_source(root, profile.source, profile.digest)
    title, body = promote_profile(text, root / profile.source)
    try:
        before, remainder = body.split(SKILL_BLOCK_START, 1)
        _, after = remainder.split(SKILL_BLOCK_END, 1)
    except ValueError as error:
        raise SkillsetError(f"{profile.source}: missing or malformed managed skill references section") from error
    references = "\n".join(f"- [{name}](#{name})" for name in profile.skills)
    body = f"{before}{SKILL_BLOCK_START}\n\n{references}\n\n{SKILL_BLOCK_END}{after}"
    return PreparedProfile(
        name=profile.name,
        version=profile.version,
        title=title,
        body=(
            f"<!-- BEGIN SKILLSET PROFILE {profile.name} version={profile.version} "
            f"skillset={lock.skillset_version} -->\n\n{body}\n\n"
            f"<!-- END SKILLSET PROFILE {profile.name} -->"
        ),
    )


def _resolve_template(root: Path, lock: Lock, profiles: tuple[LockedProfile, ...]) -> tuple[LockedTemplate, str]:
    default = lock.profile_template
    default_text = _read_source(root, default.source, default.digest)
    overrides: dict[str, tuple[LockedTemplate, str]] = {}
    for profile in profiles:
        if profile.template is not None:
            template = profile.template
            text = _read_source(root, template.source, template.digest)
            overrides[template.digest] = (template, text)
    if len(overrides) > 1:
        sources = ", ".join(template.source for template, _ in overrides.values())
        raise SkillsetError(f"conflicting profile templates: {sources}; use identical overrides or the shared template")
    return next(iter(overrides.values())) if overrides else (default, default_text)


def _validate_document(
    content: str,
    profiles: list[PreparedProfile],
    skills: list[PreparedSkill],
    parallel_skills: bool,
) -> None:
    actual = headings(content)
    if not actual or actual[0].level != 1 or actual[0].depth != 0 or sum(heading.level == 1 for heading in actual) != 1:
        raise SkillsetError("rendered AGENTS.md must start with exactly one H1 at the document level")
    lines = content.splitlines()
    expected: Counter[tuple[int, str, int]] = Counter()
    for profile in profiles:
        if content.count(profile["body"]) != 1:
            raise SkillsetError(f"rendered AGENTS.md must include profile body '{profile['name']}' exactly once")
        expected.update((heading.level, heading.text, heading.depth) for heading in headings(profile["body"]))
    expected.update((2, skill["name"], 0) for skill in skills)
    actual_counts = Counter((heading.level, heading.text, heading.depth) for heading in actual)
    for key, count in expected.items():
        if actual_counts[key] != count:
            raise SkillsetError(f"rendered AGENTS.md is missing or duplicates required H{key[0]} section '{key[1]}'")
    for skill in skills:
        if actual_counts[(2, skill["name"], 0)] != 1:
            raise SkillsetError(f"rendered AGENTS.md must contain exactly one H2 for skill '{skill['name']}'")
        skill_heading = next(heading for heading in actual if heading.level == 2 and heading.text == skill["name"])
        end = next(
            (heading.start for heading in actual if heading.start > skill_heading.start and heading.level <= 2),
            len(lines),
        )
        section = "\n".join(lines[skill_heading.end : end])
        if skill["description"] not in section:
            raise SkillsetError(f"rendered AGENTS.md must include the usage description for skill '{skill['name']}'")
    if actual_counts[(2, "Skill Collaboration", 0)] != int(parallel_skills):
        raise SkillsetError(
            "rendered AGENTS.md must include Skill Collaboration exactly when --parallel-skills is enabled"
        )


def render_profiles(
    root: Path, lock: Lock, selected: tuple[LockedProfile, ...], *, parallel_skills: bool = False
) -> RenderedProfiles:
    """Render a complete document from locked profiles, with deterministic order."""
    if not selected:
        raise SkillsetError("at least one profile is required to render AGENTS.md")
    profiles = tuple(sorted(selected, key=lambda profile: profile.name))
    prepared = [_prepare_profile(root, lock, profile) for profile in profiles]
    skill_names = tuple(dict.fromkeys(name for profile in profiles for name in profile.skills))
    locked_skills = {skill.name: skill for skill in lock.skills}
    try:
        required = tuple(locked_skills[name] for name in skill_names)
    except KeyError as error:
        raise SkillsetError(f"profile requires unknown locked skill: {error.args[0]}") from error
    skills = [
        PreparedSkill(
            name=skill.name,
            description=skill.description,
            profiles=[profile.name for profile in profiles if skill.name in profile.skills],
        )
        for skill in required
    ]
    template, text = _resolve_template(root, lock, profiles)
    environment = SandboxedEnvironment(
        undefined=StrictUndefined, autoescape=False, trim_blocks=True, lstrip_blocks=True, keep_trailing_newline=True
    )
    environment.globals.clear()
    try:
        syntax = environment.parse(text)
        if list(meta.find_referenced_templates(syntax)):
            raise SkillsetError(f"{template.source}: template imports, includes, and inheritance are not supported")
        content = environment.from_string(syntax).render(
            document_title="Agent Instructions",
            skillset_version=lock.skillset_version,
            profiles=prepared,
            skills=skills,
            parallel_skills=parallel_skills,
        )
    except TemplateError as error:
        raise SkillsetError(f"cannot render {template.source}: {error}") from error
    content = content.rstrip() + "\n"
    _validate_document(content, prepared, skills, parallel_skills)
    return RenderedProfiles(content=content, template=template, skills=required)
