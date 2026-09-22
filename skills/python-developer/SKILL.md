---
name: python-developer
description: Build type-safe, production-ready Python 3.11+ skills and agent utilities. Generates type-annotated code with mypy strict mode, pytest suites with >90% coverage, and validates with black/ruff. Use for implementing skill logic, CLI tools, data processing, async operations, and agent automation.
metadata:
  version: "1.1.0"
  domain:
    - development
  categories:
    - development
  triggers: Python skill implementation, type hints, async patterns, pytest fixtures, agent utilities
  scope: skill-implementation
  output-format: code
  related-skills: cli-developer, test-engineer, python-fact-grounded-coding
---

# Python Developer — Agent-Focused Type-Safe Development

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Development guidance](./references/development.md)

<!-- END MANAGED CATEGORY REFERENCES -->

Specialist in building production-grade Python utilities and skill implementations for the agents framework.

## When to Use This Skill

- Implementing Python-based agent utilities or helper functions
- Building CLI tools for agents (argument parsing, interactive prompts)
- Writing data processing logic for skill workflows
- Setting up async operations for agent tasks
- Creating pytest test suites for agent skills
- Optimizing agent utility performance

## Core Workflow

1. **Understand Requirements** — Review skill context, integration points, expected inputs/outputs
2. **Design Interfaces** — Define protocols, dataclasses, type aliases aligned with agent patterns
3. **Implement** — Write fully type-annotated Python with comprehensive docstrings
4. **Test** — Create pytest suite with fixtures, parametrization, >90% coverage
5. **Validate** — Run `mypy --strict`, `black`, `ruff` to confirm quality gates pass

## Agent Integration Context

This skill assumes:
- Skills are modular, single-purpose utilities within `./.agents/skills/`
- Skills should include a `SKILL.md` frontmatter with metadata and purpose
- Agent workflows reference skills by their contextual domain
- Code should be discoverable and well-documented for other agents
- Error handling must be explicit and logged

See: [skills/](../../skills/) directory structure and [backlog-builder](../backlog-builder/SKILL.md) for integration patterns.

## Constraints

### MUST DO (Agents Context)

- Type hints on all function signatures and class attributes
- Docstrings explaining integration points and expected agent context
- `pathlib.Path` for file operations (not `os.path`)
- Dataclasses or typed dicts for structured data
- Explicit error handling with descriptive messages
- PEP 8 compliance via `black` formatting
- Test coverage ≥90% for production code
- Use `X | None` over `Optional[X]` (Python 3.10+)

### MUST NOT DO

- Skip type annotations on public APIs
- Use mutable default arguments
- Ignore `mypy --strict` errors
- Hardcode paths or configuration (use environment or parameters)
- Bare `except` clauses
- Mix sync/async code without clear boundary
- Commit untested code to agent workflows
- Place business logic in inline Python interpreter calls inside Bash
    (`python -c`, `python3 -c`, or heredoc blocks). Store logic in `.py` files.

## Code Example: Agent Utility with Type Safety

```python
from pathlib import Path
from typing import Protocol
from dataclasses import dataclass

class SkillLoader(Protocol):
    """Protocol for skill discovery and loading."""
    
    def load(self, skill_id: str) -> dict[str, str]:
        """Load skill metadata and content.
        
        Args:
            skill_id: Identifier of the skill to load (e.g., 'python-developer').
        
        Returns:
            Dictionary with 'name', 'description', 'content' keys.
        
        Raises:
            FileNotFoundError: If skill not found in skills directory.
            ValueError: If skill metadata is malformed.
        """
        ...

@dataclass
class SkillMetadata:
    """Metadata extracted from SKILL.md frontmatter."""
    name: str
    description: str
    version: str
    domain: str
    triggers: list[str]

def parse_skill_frontmatter(content: str) -> SkillMetadata:
    """Parse YAML frontmatter from skill file.
    
    Args:
        content: Raw SKILL.md file content.
    
    Returns:
        Structured metadata object.
    
    Raises:
        ValueError: If frontmatter is missing or malformed.
    """
    import yaml
    import re
    
    # Extract YAML between --- delimiters
    match = re.match(r'^---\s*\n(.*?)\n---', content, re.DOTALL)
    if not match:
        raise ValueError("SKILL.md frontmatter not found. Expected: ---\\nYAML\\n---")
    
    metadata = yaml.safe_load(match.group(1))
    return SkillMetadata(
        name=metadata['name'],
        description=metadata['description'],
        version=metadata.get('metadata', {}).get('version', '1.0.0'),
        domain=metadata.get('metadata', {}).get('domain', 'unknown'),
        triggers=metadata.get('metadata', {}).get('triggers', [])
    )
```

## Testing Pattern for Agent Skills

```python
import pytest
from pathlib import Path

@pytest.fixture
def skills_dir(tmp_path: Path) -> Path:
    """Provide temporary skills directory for testing."""
    return tmp_path / "skills"

def test_parse_skill_frontmatter_valid(skills_dir: Path) -> None:
    """Test parsing valid SKILL.md frontmatter."""
    content = """---
name: example-skill
description: Test skill
metadata:
  version: "1.0.0"
  domain: testing
---
# Example Skill
"""
    meta = parse_skill_frontmatter(content)
    assert meta.name == "example-skill"
    assert meta.version == "1.0.0"

def test_parse_skill_frontmatter_missing() -> None:
    """Test error handling for missing frontmatter."""
    with pytest.raises(ValueError, match="frontmatter not found"):
        parse_skill_frontmatter("# No frontmatter here")
```

## References

- Agent skills directory — Directory layout and patterns
- **golang** language instructions — Primary language (Go); Python patterns apply to utilities
- [Test Engineer skill](../test-engineer/SKILL.md) — For comprehensive testing strategies
- [CLI Developer skill](../cli-developer/SKILL.md) — For building interactive agent tools
