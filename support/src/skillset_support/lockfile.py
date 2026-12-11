"""Generate, load, and validate deterministic skill set lock files."""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

from .catalog import LOCK_VERSION, SEMANTIC_VERSION, build_lock
from .errors import SkillsetError, UsageError
from .models import Lock, LockedFile, LockedProfile, LockedReference, LockedSkill, LockedTemplate
from .output import message, print_diff


def serialize_lock(lock: Lock) -> str:
    """Serialize a lock with stable key and item ordering."""
    return json.dumps(lock.to_dict(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def _string_tuple(value: Any, label: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise SkillsetError(f"invalid lock schema: {label} must be a string array")
    return tuple(value)


def _locked_file(value: Any, label: str) -> LockedFile:
    if not isinstance(value, dict):
        raise SkillsetError(f"invalid lock schema: {label} must be an object")
    try:
        source, target, file_digest = value["source"], value["target"], value["digest"]
    except KeyError as error:
        raise SkillsetError(f"invalid lock schema: {label} is incomplete") from error
    if not all(isinstance(item, str) for item in (source, target, file_digest)):
        raise SkillsetError(f"invalid lock schema: {label} contains invalid values")
    for field, item in (("source", source), ("target", target)):
        _require_relative_path(item, f"{label}.{field}")
    return LockedFile(source=source, target=target, digest=file_digest)


def _require_relative_path(value: str, label: str) -> None:
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts:
        raise SkillsetError(f"invalid lock schema: {label} must be a relative path without '..': {value}")


def _locked_reference(value: Any, label: str) -> LockedReference:
    locked_file = _locked_file(value, label)
    if not isinstance(value, dict) or not isinstance(value.get("name"), str):
        raise SkillsetError(f"invalid lock schema: {label} has no name")
    return LockedReference(
        source=locked_file.source,
        target=locked_file.target,
        digest=locked_file.digest,
        name=value["name"],
        categories=_string_tuple(value.get("categories"), f"{label}.categories"),
    )


def _locked_skill(value: Any, index: int) -> LockedSkill:
    label = f"skills[{index}]"
    if not isinstance(value, dict):
        raise SkillsetError(f"invalid lock schema: {label} must be an object")
    string_fields = ("name", "version", "description", "source")
    if not all(isinstance(value.get(field), str) for field in string_fields):
        raise SkillsetError(f"invalid lock schema: {label} contains invalid values")
    files = value.get("files")
    references = value.get("references")
    if not isinstance(files, list) or not isinstance(references, list):
        raise SkillsetError(f"invalid lock schema: {label} files must be arrays")
    return LockedSkill(
        name=value["name"],
        version=value["version"],
        description=value["description"],
        source=value["source"],
        domains=_string_tuple(value.get("domains"), f"{label}.domains"),
        categories=_string_tuple(value.get("categories"), f"{label}.categories"),
        script_categories=_string_tuple(value.get("scriptCategories"), f"{label}.scriptCategories"),
        files=tuple(_locked_file(item, f"{label}.files") for item in files),
        references=tuple(_locked_reference(item, f"{label}.references") for item in references),
    )


def _locked_profile(value: Any, index: int) -> LockedProfile:
    label = f"profiles[{index}]"
    if not isinstance(value, dict):
        raise SkillsetError(f"invalid lock schema: {label} must be an object")
    string_fields = ("name", "version", "description", "source", "digest")
    if not all(isinstance(value.get(field), str) for field in string_fields):
        raise SkillsetError(f"invalid lock schema: {label} contains invalid values")
    _require_relative_path(value["source"], f"{label}.source")
    return LockedProfile(
        name=value["name"],
        version=value["version"],
        description=value["description"],
        source=value["source"],
        digest=value["digest"],
        skills=_string_tuple(value.get("skills"), f"{label}.skills"),
        template=_locked_template(value["template"], f"{label}.template")
        if value.get("template") is not None
        else None,
    )


def _locked_template(value: Any, label: str) -> LockedTemplate:
    if not isinstance(value, dict) or not all(isinstance(value.get(field), str) for field in ("source", "digest")):
        raise SkillsetError(f"invalid lock schema: {label} must contain source and digest strings")
    _require_relative_path(value["source"], f"{label}.source")
    if not value["source"] or not re.fullmatch(r"[0-9a-f]{64}", value["digest"]):
        raise SkillsetError(f"invalid lock schema: {label} contains an empty source or invalid digest")
    return LockedTemplate(source=value["source"], digest=value["digest"])


def load_lock(path: Path) -> Lock:
    """Load and minimally validate a committed lock file."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SkillsetError(f"invalid lock file {path}: {error}") from error
    if not isinstance(value, dict) or value.get("lockVersion") != LOCK_VERSION:
        raise SkillsetError(f"invalid lock schema: {path}; regenerate with support/bin/skillset lock")
    version = value.get("skillsetVersion")
    skills = value.get("skills")
    profiles = value.get("profiles")
    if (
        not isinstance(version, str)
        or not SEMANTIC_VERSION.fullmatch(version)
        or not isinstance(skills, list)
        or not isinstance(profiles, list)
    ):
        raise SkillsetError(f"invalid lock schema: {path}")
    return Lock(
        lock_version=LOCK_VERSION,
        skillset_version=version,
        categories=_string_tuple(value.get("categories"), "categories"),
        skills=tuple(_locked_skill(skill, index) for index, skill in enumerate(skills)),
        profiles=tuple(_locked_profile(profile, index) for index, profile in enumerate(profiles)),
        profile_template=_locked_template(value.get("profileTemplate"), "profileTemplate"),
    )


def validate_lock(root: Path, path: Path) -> None:
    """Require the lock file to exactly match regenerated catalog content."""
    lock = load_lock(path)
    expected = serialize_lock(build_lock(root, lock.skillset_version))
    actual = path.read_text(encoding="utf-8")
    if actual != expected:
        print_diff(
            difflib.unified_diff(
                actual.splitlines(keepends=True),
                expected.splitlines(keepends=True),
                fromfile=str(path),
                tofile="generated skillset.lock",
            ),
            stderr=True,
        )
        raise SkillsetError("skillset.lock is out of date; run support/bin/skillset lock")


def bump_version(version: str, level: str) -> str:
    """Increment one semantic-version component."""
    if not SEMANTIC_VERSION.fullmatch(version):
        raise SkillsetError(f"invalid skill set semantic version: {version}")
    major, minor, patch = (int(part) for part in version.split("."))
    if level == "major":
        return f"{major + 1}.0.0"
    if level == "minor":
        return f"{major}.{minor + 1}.0"
    if level == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise UsageError(f"invalid bump level '{level}'; expected major, minor, or patch")


def write_lock(path: Path, lock: Lock) -> None:
    """Atomically replace a lock file with generated content."""
    descriptor, temporary_name = tempfile.mkstemp(dir=path.parent, text=True)
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(serialize_lock(lock))
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def run_lock_command(root: Path, namespace: argparse.Namespace) -> int:
    """Generate or validate the committed lock from parsed arguments."""
    path = root / "skillset.lock"
    requested_version = namespace.version
    bump = namespace.bump
    if namespace.check and (requested_version or bump):
        raise UsageError("--check cannot be combined with --version or --bump")
    if namespace.check:
        validate_lock(root, path)
        message("skillset.lock is valid and current.", style="green")
        return 0
    current_version = "1.0.0"
    if path.exists():
        try:
            previous = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise SkillsetError(f"cannot read existing release version from {path}: {error}") from error
        if not isinstance(previous, dict) or not isinstance(previous.get("skillsetVersion"), str):
            raise SkillsetError(f"invalid skillsetVersion in {path}")
        current_version = previous["skillsetVersion"]
        if not SEMANTIC_VERSION.fullmatch(current_version):
            raise SkillsetError(f"invalid skillsetVersion in {path}: {current_version}")
    version = requested_version or current_version
    if bump:
        version = bump_version(version, bump)
    write_lock(path, build_lock(root, version))
    message(f"Updated skillset.lock to version {version}.", style="green")
    return 0
