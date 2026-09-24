"""Shared exceptions and exit statuses for the skill set CLI."""


class SkillsetError(Exception):
    """Report a catalog, lock, or installation failure to the user."""


class UsageError(SkillsetError):
    """Report invalid command-line input."""
