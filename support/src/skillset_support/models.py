"""Typed source and lock models for the skill catalog."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Reference:
    """A validated source reference."""

    path: Path
    source: str
    name: str
    description: str
    categories: tuple[str, ...]


@dataclass(frozen=True)
class Skill:
    """A validated source skill."""

    path: Path
    source: str
    name: str
    version: str
    description: str
    domains: tuple[str, ...]
    categories: tuple[str, ...]
    script_categories: tuple[str, ...]


@dataclass(frozen=True)
class Profile:
    """A validated source profile."""

    path: Path
    source: str
    name: str
    version: str
    description: str
    skills: tuple[str, ...]
    template: Path | None


@dataclass(frozen=True)
class LockedTemplate:
    """A repository template pinned by source and digest."""

    source: str
    digest: str

    def to_dict(self) -> dict[str, str]:
        """Return a JSON-compatible representation."""
        return {"source": self.source, "digest": self.digest}


@dataclass(frozen=True)
class LockedFile:
    """A source file pinned by digest and installation target."""

    source: str
    target: str
    digest: str

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible representation."""
        return {
            "source": self.source,
            "target": self.target,
            "digest": self.digest,
        }


@dataclass(frozen=True)
class LockedReference(LockedFile):
    """A locked instruction resolved for a skill."""

    name: str
    categories: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible representation."""
        value = super().to_dict()
        value.update({"name": self.name, "categories": list(self.categories)})
        return value


@dataclass(frozen=True)
class LockedSkill:
    """A complete installable skill recorded in the lock."""

    name: str
    version: str
    description: str
    source: str
    domains: tuple[str, ...]
    categories: tuple[str, ...]
    script_categories: tuple[str, ...]
    files: tuple[LockedFile, ...]
    references: tuple[LockedReference, ...]

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible representation."""
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "source": self.source,
            "domains": list(self.domains),
            "categories": list(self.categories),
            "scriptCategories": list(self.script_categories),
            "files": [file.to_dict() for file in self.files],
            "references": [reference.to_dict() for reference in self.references],
        }


@dataclass(frozen=True)
class LockedProfile:
    """An installable AGENTS.md profile recorded in the lock."""

    name: str
    version: str
    description: str
    source: str
    digest: str
    skills: tuple[str, ...]
    template: LockedTemplate | None

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible representation."""
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "source": self.source,
            "digest": self.digest,
            "skills": list(self.skills),
            "template": self.template.to_dict() if self.template else None,
        }


@dataclass(frozen=True)
class Lock:
    """The reproducible skill set release snapshot."""

    lock_version: int
    skillset_version: str
    categories: tuple[str, ...]
    skills: tuple[LockedSkill, ...]
    profiles: tuple[LockedProfile, ...]
    profile_template: LockedTemplate

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible representation."""
        return {
            "lockVersion": self.lock_version,
            "skillsetVersion": self.skillset_version,
            "categories": list(self.categories),
            "skills": [skill.to_dict() for skill in self.skills],
            "profiles": [profile.to_dict() for profile in self.profiles],
            "profileTemplate": self.profile_template.to_dict(),
        }
