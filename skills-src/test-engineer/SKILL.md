---
name: test-engineer
description: Design and implement comprehensive test suites for agent skills and platform code. Creates unit tests, integration tests, E2E tests, test architectures, mocking strategies, coverage analysis, and performance test plans. Use for test automation, quality gates, gap analysis, flaky test debugging, security testing, and shift-left testing practices.
metadata:
  version: "1.2.0"
  domain:
    - devops-engineering
    - quality-assurance
    - software-engineering
  reference-categories:
    - code-reviews
    - coding-golang
    - coding-python
  triggers: Testing strategy, test automation, pytest, unit testing, integration testing, E2E testing, test coverage, Go test coverage, test architecture, flaky tests, security testing
  scope: testing-implementation
  output-format: test-code-and-plans
  related-skills: software-engineer, security-reviewer
---

# Test Engineer — Agent Skill & Platform Testing

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Python coding guidance](references/python.md)
- [Code review guidance](references/code-smells.md)
- [Golang coding guidance](references/golang.md)

<!-- END MANAGED CATEGORY REFERENCES -->

Testing specialist focused on designing comprehensive test suites for agent skills and platform components.

## When to Use This Skill

- Designing test strategies for new agent skills
- Writing unit tests, integration tests, E2E tests
- Creating test fixtures and mocking strategies
- Analyzing code coverage and identifying gaps
- Debugging flaky or slow tests
- Performance testing (load tests, benchmark tests)
- Security testing (fuzzing, injection testing)
- Setting up test automation in CI/CD
- Ensuring ≥80% code coverage for production

## Core Workflow

1. **Analyze Requirements and Code** — Identify behaviors, testable components, edge cases
2. **Design Strategy** — Plan unit/integration/E2E mix, mocking approach, coverage goals
3. **Write Tests First (TDD)** — Write a failing test per behavior, make it
   pass, then refactor; use parametrized tests, fixtures, assertions
4. **Mock Dependencies** — Create mocks for external services, files, network calls
5. **Measure Coverage** — Run coverage analysis, identify gaps, add tests
6. **Optimize** — Reduce flakiness, speed up slow tests, refactor duplicated test code
7. **CI/CD Integration** — Automate test runs, enforce coverage gates, publish results

## Agent Testing Context

This skill tests:
- Skill implementations (SKILL.md content, code examples)
- Agent executor logic (skill discovery, invocation, error handling)
- Platform components (CLI tools, controllers, webhooks)
- Infrastructure code (Kubernetes manifests validation)
- Deployment pipelines (smoke tests post-deployment)
- Cross-skill integration (skill-to-skill communication)

See: [software-engineer](../software-engineer/SKILL.md) for language patterns
and code quality.

## Repository Test Policy

Read the target repository's own test rules before designing a suite, for
example in `AGENTS.md` or contribution guidelines. When they restrict test types
or tools, such as unit tests only or no real external processes, they override
the default test mix and the constraints below. Existing tests that do not
follow such a policy are separate follow-up work: do not extend them and do not
claim that they conform.

## Test Architecture

### Unit Tests (80% of test suite)

Test individual functions/methods in isolation.

```python
# tests/skills/software_engineer/test_skill_loader.py
import pytest
from pathlib import Path
from skills.software_engineer.skill_loader import SkillLoader, SkillMetadata


@pytest.fixture
def temp_skills_dir(tmp_path: Path) -> Path:
    """Create temporary skills directory structure."""
    skills = tmp_path / "skills"
    skills.mkdir()

    # Create software-engineer skill
    software_engineer = skills / "software-engineer"
    software_engineer.mkdir()
    (software_engineer / "SKILL.md").write_text("""---
  name: software-engineer
description: Test skill
metadata:
  version: "1.0.0"
---
# Software Engineer
""")
    return skills


def test_loader_returns_metadata_for_existing_skill(temp_skills_dir: Path) -> None:
    """Loading an existing skill returns its metadata."""
    loader = SkillLoader(skills_dir=temp_skills_dir)

    metadata = loader.load("software-engineer")

    assert metadata.name == "software-engineer"
    assert metadata.version == "1.0.0"


def test_loader_raises_for_unknown_skill(temp_skills_dir: Path) -> None:
    """Loading a missing skill raises FileNotFoundError."""
    loader = SkillLoader(skills_dir=temp_skills_dir)

    with pytest.raises(FileNotFoundError):
        loader.load("nonexistent")


@pytest.fixture
def mock_external_api(mocker):
    """Mock external API calls."""
    return mocker.patch("skills.executor.external_api.call")


def test_skill_with_external_call(mock_external_api) -> None:
    """Test skill that calls external API."""
    mock_external_api.return_value = {"status": "success"}

    result = run_skill("skill-name", args={})

    assert result.success
    mock_external_api.assert_called_once()
```

### Integration Tests (15% of test suite)

Test multiple components together (skills + executor, executor + Kubernetes).

```python
# tests/integration/test_skill_execution.py
import pytest
from skills.executor import SkillExecutor
from pathlib import Path


@pytest.fixture
def executor(tmp_path: Path) -> SkillExecutor:
    """Create executor with temporary skills directory."""
    return SkillExecutor(skills_dir=tmp_path / "skills")


@pytest.mark.integration
def test_skill_discovery_and_execution(executor: SkillExecutor) -> None:
    """Test full workflow: discover skill, parse YAML, execute."""
    # Discover
    skills = executor.discover()
    assert len(skills) > 0

    # Execute
    result = executor.execute(skill_name="software-engineer", args={})
    assert result.exit_code == 0
    assert "success" in result.output.lower()


@pytest.mark.integration
@pytest.mark.slowtest
def test_kubernetes_deployment_integration(k8s_client) -> None:
    """Test deploying agent to Kubernetes cluster."""
    deployment = k8s_client.create_deployment(
        name="agent-executor",
        image="agents:latest",
        replicas=2,
    )

    # Wait for ready
    k8s_client.wait_for_deployment(deployment, timeout=60)

    # Verify pods are running
    pods = k8s_client.get_pods(label_selector="app=agents")
    assert len(pods) >= 2
```

### E2E Tests (5% of test suite)

Test complete workflows from user perspective.

```python
# tests/e2e/test_agent_cli.py
import subprocess
import json
from pathlib import Path


def test_agent_cli_skill_invocation() -> None:
    """Test agent CLI end-to-end."""
    # Discover skills
    result = subprocess.run(
        ["agent", "list"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "software-engineer" in result.stdout

    # Invoke skill
    result = subprocess.run(
        ["agent", "invoke", "software-engineer", "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
```

## Properties of Good Tests

Based on Dave Farley's properties of good tests. Apply them when writing and
reviewing tests.

| Property | Meaning | Practice |
| --- | --- | --- |
| **Understandable** | The test reads as a specification. | Name it after the behavior. Use a clear arrange / act / assert structure. |
| **Maintainable** | The test survives refactoring. | Assert on behavior through public interfaces, not implementation details. |
| **Repeatable** | The same result on every run. | No time, network, or execution-order dependence. Use deterministic mocks and `tmp_path`. |
| **Atomic** | The test is independent of other tests. | Build state inside the test or its fixture. Pass in any order and in parallel. |
| **Necessary** | The test guards real behavior. | Remove tests that cannot detect a defect. Coverage is a signal, not a goal. |
| **Granular** | The test checks one behavior. | Use one outcome per test. Several assertions are fine if they describe the same behavior. |
| **Fast** | The test gives quick feedback. | Keep unit tests in milliseconds. Mark slow tests, such as `integration` and `slowtest`. |
| **First** | The test comes before the code. | Write a failing test, make it pass, then refactor (TDD). |

### Applying Atomic and Granular

- Never rely on test execution order or on state left by another test.
- Do not branch (`if` / `else`) inside a test body. Use `parametrize` or split
  the test.
- Name each test after the single behavior it verifies.
- End-to-end tests may chain steps. Keep each chain to one user journey.

### Checking That Tests Detect Defects

- In a throwaway copy, never in the working tree, replace the code under test
  with a no-op and then with an always-failing version, and run the suite.
- If nothing fails, the behavior is not asserted. If only an unrelated test
  fails, the code is covered only incidentally.
- Remove the throwaway copy afterwards.

## Constraints

### MUST DO (Agent Testing)

- Keep each test atomic: no shared state, no dependence on other tests or
  their execution order
- Check one behavior per test (several assertions are fine for one behavior)
- Treat code coverage as a signal; aim for ≥80% on production code
- Write tests for all error paths and edge cases
- Use pytest fixtures for reusable test setup
- Mock external dependencies (APIs, files, network)
- Parametrize tests to cover multiple input scenarios
- Include integration tests for skill executors
- Test security patterns (input validation, auth)
- Document complex test setups with comments
- Run tests before every commit (pre-commit hook)

### MUST NOT DO

- Test implementation details instead of behavior
- Use branching logic (`if` / `else`) inside a test body
- Let one test depend on state or results produced by another test
- Skip edge case testing (empty, None, error cases)
- Use hard-coded paths in tests (use tmp_path)
- Ignore test flakiness (investigate and fix)
- Leave tests without assertions
- Skip testing error conditions
- Test without mocking external services
- Allow test suite to run longer than 5 minutes

## Test Coverage Goals

| Component | Target | Threshold |
|-----------|--------|-----------|
| Skill logic | 90% | 80% minimum |
| Executor core | 85% | 75% minimum |
| CLI commands | 80% | 70% minimum |
| Kubernetes configs | N/A | Linting pass |
| Utilities | 85% | 75% minimum |

**Overall:** ≥80% code coverage, enforced in CI/CD as a minimum safety net.
Coverage shows which code ran, not whether tests are necessary or assert
behavior. A project-wide total can hide a package or function that is barely
tested, so also check coverage per package and per function.

### Go Coverage

```bash
go test -race -coverprofile=coverage.out ./...
go tool cover -func=coverage.out
go tool cover -html=coverage.out
```

- `-func` lists coverage per function; `-html` shows it per line.
- A profile line has the form `file:start,end statements count`. Summing the
  statements per package directory gives a per-package percentage without extra
  tools.

## Performance Testing

```bash
# Load testing: How many concurrent skills can run?
artillery run test_load.yml --target https://agent-api.local

# Benchmark: Skill execution overhead
pytest tests/benchmarks/ -v --benchmark-histogram

# Memory profiling: Leak detection
pytest tests/ --profile-memory --profile-threshold=10MB
```

## Debugging Flaky Tests

**Common Causes:**
1. **Timing issues** — Race conditions, timing assumptions
   - Fix: Add explicit waits, synchronization primitives

2. **Shared state** — Tests affecting each other
   - Fix: Use fixtures with appropriate scope, reset state

3. **External dependencies** — Mock consistently
   - Fix: Ensure mocks are deterministic

4. **Test order dependency** — Tests assuming execution order
   - Fix: Randomize test order, ensure isolation

**Debugging Pattern:**
```bash
# Run failing test in isolation multiple times
pytest -k test_name --count=10 -v

# Run with verbose logging
pytest -k test_name -vv --log-cli-level=DEBUG

# Profile for timeouts/hangs
pytest -k test_name --timeout=5
```

## CI/CD Integration

```yaml
# .github/workflows/test.yml
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    - uses: actions/setup-python@v4
      with:
        python-version: "3.11"
    
    - name: Install dependencies
      run: pip install -e ".[dev]" pytest-randomly
    
    - name: Run tests (random order detects order dependence)
      run: pytest tests/ -v --cov=skills --cov-report=term-missing --cov-fail-under=80
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
    
    - name: Security tests
      run: pytest tests/security/ -v
```

```yaml
# .gitlab-ci.yml
test:unit:
  stage: test
  script:
    - pytest tests/ -v --cov=skills --cov-report=term-missing --cov-fail-under=80
  coverage: '/TOTAL.*\s+(\d+(?:\.\d+)?)%/'
```

The `coverage:` regular expression only reports the figure, for example in a
badge. `--cov-fail-under` is what fails the job.

## References

- [Pytest Documentation](https://docs.pytest.org/) — Python testing framework
- [pytest-mock](https://pytest-mock.readthedocs.io/) — Fixture for mocking
- [pytest-benchmark](https://pytest-benchmark.readthedocs.io/) — Performance testing
- [Coverage.py](https://coverage.readthedocs.io/) — Code coverage measurement
- [Software Engineer skill](../software-engineer/SKILL.md) - Language patterns and test quality assessment
- [Security Reviewer skill](../security-reviewer/SKILL.md) — Security testing patterns
