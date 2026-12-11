"""Consistent terminal styling for human-readable CLI output."""

from __future__ import annotations

from collections.abc import Iterable

from rich.console import Console
from rich.text import Text


def create_console(*, stderr: bool = False, highlight: bool = False) -> Console:
    """Create a console that emits styles only to color-enabled terminals."""
    console = Console(stderr=stderr, highlight=highlight)
    if not console.is_terminal or console.no_color:
        return Console(stderr=stderr, highlight=highlight, color_system=None)
    return console


def message(text: str, *, style: str = "", stderr: bool = False, end: str = "\n") -> None:
    """Print literal human-readable text without markup, highlighting, or wrapping."""
    console = create_console(stderr=stderr)
    trailing = text[len(text.rstrip()) :]
    console.print(
        Text(
            text[: -len(trailing)] if trailing else text,
            style=style if console.is_terminal and not console.no_color else "",
        ),
        end=f"{trailing}{end}",
        soft_wrap=True,
    )


def field(label: str, value: str) -> None:
    """Print a metadata field with a blue label and an unstyled value."""
    console = create_console()
    text = Text(f"{label}:", style="bold blue" if console.is_terminal and not console.no_color else "")
    text.append(f"{' ' * max(1, 10 - len(label))}{value}")
    console.print(text, soft_wrap=True)


def print_diff(lines: Iterable[str], *, stderr: bool = False) -> None:
    """Print a unified diff with terminal colors and unchanged text."""
    for index, line in enumerate(lines):
        if index < 2:
            style = "bold"
        elif line.startswith("@@"):
            style = "cyan"
        elif line.startswith("+"):
            style = "green"
        elif line.startswith("-"):
            style = "red"
        else:
            style = ""
        message(
            line,
            style=style,
            stderr=stderr,
            end="" if line.endswith("\n") else "\n\\ No newline at end of file\n",
        )
