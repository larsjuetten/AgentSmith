"""Read-only, file-level installation previews."""

from __future__ import annotations

import difflib
import os
from pathlib import Path

from .errors import SkillsetError
from .output import message, print_diff


def _read_bytes(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as error:
        raise SkillsetError(f"cannot preview {path}: {error}") from error


def _print_text(data: bytes, label: str) -> None:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        message(f"  {label}: binary content ({len(data)} bytes)", style="yellow")
        return
    print(text, end="" if text.endswith("\n") else "\n")


def preview_file(
    destination: Path,
    proposed: bytes | None,
    *,
    source: Path | None = None,
    content: bool = False,
    diff: bool = False,
) -> None:
    """Report one copy, create, overwrite, or removal without following symlinks."""
    linked = any(path.is_symlink() for path in (destination, *destination.parents))
    exists = destination.exists() or destination.is_symlink()
    action = "remove" if proposed is None else "overwrite" if exists else "copy" if source else "create"
    origin = f"{source} -> " if source is not None else ""
    message(f"would {action} file {origin}{destination}", style="yellow" if action == "remove" else "cyan")
    if content and proposed is not None:
        message(f"--- content: {destination} ---", style="bold blue")
        _print_text(proposed, "content")
    if not diff:
        return
    if linked or (exists and not destination.is_file()):
        message(f"  diff unavailable for symlink or non-regular destination: {destination}", style="yellow")
        return
    previous = _read_bytes(destination) if exists else b""
    replacement = proposed if proposed is not None else b""
    if previous == replacement:
        message("  no content changes", style="dim")
        return
    try:
        old_text = previous.decode("utf-8")
        new_text = replacement.decode("utf-8")
    except UnicodeDecodeError:
        message("  binary files differ", style="yellow")
        return
    lines = difflib.unified_diff(
        old_text.splitlines(keepends=True),
        new_text.splitlines(keepends=True),
        fromfile=str(destination) if exists else "/dev/null",
        tofile=str(destination) if proposed is not None else "/dev/null",
    )
    print_diff(lines)


def preview_removals(
    directory: Path,
    *,
    keep: frozenset[Path] = frozenset(),
    diff: bool = False,
) -> None:
    """List removed files deterministically, without descending into symlinks."""

    def fail(error: OSError) -> None:
        raise SkillsetError(f"cannot preview removals in {directory}: {error}") from error

    for parent, directories, files in os.walk(directory, followlinks=False, onerror=fail):
        directories.sort()
        paths = [Path(parent) / name for name in files]
        paths.extend(Path(parent) / name for name in directories if (Path(parent) / name).is_symlink())
        for path in sorted(paths):
            if path not in keep:
                preview_file(path, None, diff=diff)


def preview_copy(source: Path, destination: Path, *, content: bool, diff: bool) -> None:
    """Preview an exact source copy, reading source bytes only when requested."""
    proposed = _read_bytes(source) if content or diff else b""
    preview_file(destination, proposed, source=source, content=content, diff=diff)
