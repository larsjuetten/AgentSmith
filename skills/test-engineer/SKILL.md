---
name: test-engineer
description: Design and implement comprehensive test suites for agent skills and platform code. Creates unit tests, integration tests, E2E tests, test architectures, mocking strategies, coverage analysis, and performance test plans. Use for test automation, quality gates, gap analysis, flaky test debugging, security testing, and shift-left testing practices.
metadata:
  version: "1.1.0"
  domain:
    - quality-assurance
  categories:
    - development
    - review
  triggers: Testing strategy, test automation, pytest, unit testing, integration testing, E2E testing, test coverage, test architecture, flaky tests, security testing
  scope: testing-implementation
  output-format: test-code-and-plans
  related-skills: code-reviewer, python-developer, security-reviewer
---

# Test Engineer — Agent Skill & Platform Testing

<!-- BEGIN MANAGED CATEGORY REFERENCES -->
## Category References

- [Development guidance](./references/development.md)
- [Review guidance](./references/review.md)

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

1. **Analyze Code** — Review implementation, identify testable components, edge cases
2. **Design Strategy** — Plan unit/integration/E2E mix, mocking approach, coverage goals
3. **Write Tests** — Implement parametrized tests, fixtures, assertions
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

See: [python-developer](../python-developer/SKILL.md) for language patterns, [code-reviewer](../code-reviewer/SKILL.md) for code quality.

## Test Architecture

### Unit Tests (80% of test suite)

Test individual functions/methods in isolation.

```python
# tests/skills/python_developer/test_skill_loader.py
import pytest
from pathlib import Path
from skills.python_developer.skill_loader import SkillLoader, SkillMetadata

@pytest.fixture
def temp_skills_dir(tmp_path: Path) -> Path:
    """Create temporary skills directory structure."""
    skills = tmp_path / "skills"
    skills.mkdir()
    
    # Create python-developer skill
    python_developer = skills / "python-developer"
    python_developer.mkdir()
    (python_developer / "SKILL.md").write_text("""---
name: python-developer
description: Test skill
metadata:
  version: "1.0.0"
---
# Python Developer
""")
    return skills

@pytest.mark.parametrize("skill_name,should_exist", [
    ("python-developer", True),
    ("nonexistent", False),
])
def test_skill_loader(temp_skills_dir: Path, skill_name: str, should_exist: bool) -> None:
    """Test skill discovery and loading."""
    loader = SkillLoader(skills_dir=temp_skills_dir)
    
    if should_exist:
        metadata = loader.load(skill_name)
        assert metadata.name == skill_name
        assert metadata.version == "1.0.0"
    else:
        with pytest.raises(FileNotFoundError):
            loader.load(skill_name)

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
    result = executor.execute(skill_name="python-developer", args={})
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
    assert "python-developer" in result.stdout
    
    # Invoke skill
    result = subprocess.run(
        ["agent", "invoke", "python-developer", "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
```

## Constraints

### MUST DO (Agent Testing)

- Achieve ≥80% code coverage for production code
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

**Overall:** ≥80% code coverage, enforced in CI/CD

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
      run: pip install -e ".[dev]"
    
    - name: Run tests
      run: pytest tests/ -v --cov=skills --cov-report=term-missing --cov-fail-under=80
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
    
    - name: Security tests
      run: pytest tests/security/ -v
```

## References

- [Pytest Documentation](https://docs.pytest.org/) — Python testing framework
- [pytest-mock](https://pytest-mock.readthedocs.io/) — Fixture for mocking
- [pytest-benchmark](https://pytest-benchmark.readthedocs.io/) — Performance testing
- [Coverage.py](https://coverage.readthedocs.io/) — Code coverage measurement
- [Python Developer skill](../python-developer/SKILL.md) — Language patterns and testing examples
- [Code Reviewer skill](../code-reviewer/SKILL.md) — Test quality assessment
- [Security Reviewer skill](../security-reviewer/SKILL.md) — Security testing patterns
