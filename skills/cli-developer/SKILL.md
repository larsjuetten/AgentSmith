---
name: cli-developer
description: Build command-line interfaces for agent skill deployment and platform tooling. Creates argument parsing, interactive prompts, progress indicators, and shell completion scripts. Use for agent CLI tools, deployment automation, interactive skill discovery, configuration management, and cross-platform terminal applications using Go (primary), Python, or shell.
metadata:
  version: "1.1.0"
  domain:
    - software-engineering
  categories:
    - coding-clean-code
    - coding-golang
    - coding-python
    - coding-shell-scripts
  triggers: CLI tool building, argument parsing, interactive prompts, shell completions, agent tooling, deployment automation
  scope: tooling-implementation
  output-format: code
  related-skills: software-engineer, devops-engineer, backlog-builder
---

# CLI Developer — Agent Platform & Skill Tooling

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Clean code guidance](../../references/coding-clean-code.md)
- [Go coding guidance](../../references/coding-golang.md)
- [Python coding guidance](../../references/coding-python.md)
- [Shell coding guidance](../../references/coding-shell-scripts.md)

<!-- END MANAGED CATEGORY REFERENCES -->

Specialist in building command-line interfaces for agent skill discovery, deployment, and platform automation.

## When to Use This Skill

- Building CLI tools for agent skill discovery and invocation
- Creating deployment and configuration management CLIs for agents
- Implementing interactive prompts for agent workflow automation
- Adding shell completion scripts (bash, zsh, fish)
- Building progress indicators and spinners for long-running agent tasks
- Creating cross-platform terminal applications for agent platforms
- Designing user-friendly agent control tools

## Core Workflow

1. **Understand Requirements** — Review agent tool purpose, user workflows, deployment context
2. **Design CLI Structure** — Plan command hierarchy, flags, subcommands aligned with agent patterns
3. **Implement** — Write argument parsing, validation, interactive flows (use Go with Cobra or Python with Click/Typer)
4. **Add Feedback** — Implement progress bars, spinners, colored output for long operations
5. **Validate** — Test argument parsing, edge cases, help text clarity
6. **Ship** — Generate shell completions, provide installation docs

## Agent Context

This skill assumes:
- CLI tools support agent skill discovery from `./skills/` directory
- Tools can invoke skills programmatically or interactively
- Credentials/secrets come from environment or sealed secret stores
- Commands should fail fast with clear error messages
- Help text links to agent documentation and skill references

See: [devops-engineer](../devops-engineer/SKILL.md) for platform automation context, [backlog-builder](../backlog-builder/SKILL.md) for workflow examples.

## Constraints

### MUST DO (Agent Context)

- Design CLIs that align with skill naming and directory structure
- Use clear, hierarchical command structures (agent → skill → action)
- Provide `--help` for all commands and flags
- Fail fast with actionable error messages
- Generate shell completions for bash, zsh, fish
- Support environment variable overrides for configuration
- Log errors to stderr, results to stdout
- Document command examples in help text

### MUST NOT DO

- Require interactive password entry (use secret managers)
- Hardcode paths or configuration (use flags or environment)
- Ignore error handling (all operations must fail gracefully)
- Create overly complex command hierarchies (keep depth ≤3)
- Skip validation of user input
- Leave commands without help text
- Embed inline Python interpreter calls in Bash scripts
	(`python -c`, `python3 -c`, or heredoc Python). Use dedicated `.py` files instead.

## Example: Agent Skill CLI (Go with Cobra)

```go
package main

import (
	"fmt"
	"os"
	"path/filepath"
	"github.com/spf13/cobra"
)

var rootCmd = &cobra.Command{
	Use:   "agent",
	Short: "Agent skill discovery and invocation",
	Long: `Agent CLI for discovering, validating, and invoking skills from ./skills directory.
	
See: https://github.com/lars.juetten/agents/skills for available skills.`,
}

var listCmd = &cobra.Command{
	Use:   "list",
	Short: "List all available skills",
	RunE: func(cmd *cobra.Command, args []string) error {
		skillsDir := filepath.Join(".", "skills")
		entries, err := os.ReadDir(skillsDir)
		if err != nil {
			return fmt.Errorf("failed to read skills directory: %w", err)
		}
		
		fmt.Println("Available Skills:")
		for _, entry := range entries {
			if entry.IsDir() {
				skillMD := filepath.Join(skillsDir, entry.Name(), "SKILL.md")
				if _, err := os.Stat(skillMD); err == nil {
					fmt.Printf("  - %s\n", entry.Name())
				}
			}
		}
		return nil
	},
}

var invokeCmd = &cobra.Command{
	Use:   "invoke SKILL [ARGS...]",
	Short: "Invoke a skill with given arguments",
	Args:  cobra.MinimumNArgs(1),
	RunE: func(cmd *cobra.Command, args []string) error {
		skill := args[0]
		skillMD := filepath.Join(".", "skills", skill, "SKILL.md")
		
		if _, err := os.Stat(skillMD); err != nil {
			return fmt.Errorf("skill '%s' not found in ./skills directory", skill)
		}
		
		fmt.Printf("✓ Invoking skill: %s\n", skill)
		// Implementation here: load skill, parse YAML, execute
		return nil
	},
}

func init() {
	rootCmd.AddCommand(listCmd)
	rootCmd.AddCommand(invokeCmd)
}

func main() {
	if err := rootCmd.Execute(); err != nil {
		os.Exit(1)
	}
}
```

## Example: Shell Completion (Cobra)

```bash
# Generate bash completion
agent completion bash > /etc/bash_completion.d/agent

# Generate zsh completion
agent completion zsh > /usr/local/share/zsh/site-functions/_agent

# In ~/.bashrc or ~/.zshrc
source <(agent completion bash)
source <(agent completion zsh)
```

## Example: Interactive Prompt (Python with Typer)

```python
import typer
from pathlib import Path
from typing import Optional

app = typer.Typer(help="Agent skill platform CLI")

@app.command()
def discover(
    pattern: Optional[str] = typer.Option(
        None,
        "--filter",
		help="Filter skills by name pattern (e.g., 'engineer' matches software-engineer)",
    ),
):
    """Discover available agent skills."""
    skills_dir = Path("./skills")
    
    skills = [d.name for d in skills_dir.iterdir() if d.is_dir()]
    if pattern:
        skills = [s for s in skills if pattern.lower() in s.lower()]
    
    if not skills:
        typer.echo(f"No skills found matching: {pattern}", err=True)
        raise typer.Exit(1)
    
    typer.echo("Available Skills:", color=True)
    for skill in sorted(skills):
        typer.echo(f"  🎯 {skill}")

@app.command()
def status(skill: str):
    """Check status of a skill."""
    skill_dir = Path("./skills") / skill
    if not skill_dir.exists():
        typer.echo(f"❌ Skill '{skill}' not found", err=True)
        raise typer.Exit(1)
    
    typer.echo(f"✅ Skill '{skill}' is available", fg=typer.colors.GREEN)

if __name__ == "__main__":
    app()
```

## Testing CLI Tools

```bash
# Test argument parsing
agent list
agent invoke unknown-skill 2>&1 | grep "not found"

# Test help text
agent --help
agent invoke --help

# Test environment variable overrides
SKILLS_DIR=/custom/path agent list

# Test shell completions
source <(agent completion bash)
agent in<TAB>  # Should complete to "invoke"
```

## References

- [Go: Cobra CLI Framework](https://cobra.dev/) — Powerful CLI library with command hierarchy, flags, completion generation
- [Python: Typer](https://typer.tiangolo.com/) — Modern CLI builder with type hints and auto-completion
- [Python: Click](https://click.palletsprojects.com/) — Composable CLI creation kit
- [Agent skills directory](../../skills/) — Available skills structure
- [DevOps Engineer skill](../devops-engineer/SKILL.md) — Automation context for deployment CLIs
