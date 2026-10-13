"""Shared exceptions and exit statuses for the skill set CLI."""


class SkillsetError(Exception):
    """Report a catalog, lock, or installation failure to the user."""


class UsageError(SkillsetError):
    """Report invalid command-line input."""

    def __init__(self, message: str, help_text: str = "") -> None:
        """Store the message and optional usage or help of the failing parser."""
        super().__init__(message)
        self.help_text = help_text
