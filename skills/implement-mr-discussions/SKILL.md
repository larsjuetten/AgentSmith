---
name: Implement MR Review Discussions
description: Resolve code review findings from GitLab MR discussions, sorted by criticality
applyTo:
  - When resolving review feedback from merge requests
  - When implementing fixes for BLOCKING, Minor, or Enhancement issues
  - When marking MR discussions as resolved
skills:
  - code-reviewer (for analysis)
  - test-master (for test coverage issues)
  - python-pro, cli-developer, etc. (language-specific fixes)
  - tech-explainer (for documentation)
  - security-reviewer (for security issues)
---

# Implement MR Review Discussions

## What This Skill Does

Automates the workflow for resolving code review feedback from GitLab merge request discussions. Fetches discussions, sorts by criticality (BLOCKING → Minor → Enhancement), presents prioritized selections to the user, implements fixes using appropriate skills, and marks discussions resolved.

## When to Use

- After review findings are posted to an MR via [telecontext-gitlab-review](../telecontext-gitlab-review/SKILL.md)
- When author needs to implement review feedback
- When resolving blocking issues before MR approval
- When iterating on code quality improvements
- When tracking discussion resolution status in GitLab

## How It Works

### 1. Fetch Discussions

Retrieve all discussions from the target MR:

```python
result = gitlab_merge_request_discussion_list(
  mergeRequestIid=3,
  projectId="lars.juetten/agents"
)
# Returns: [Discussion, Discussion, ...]
```

Each discussion contains:
- `id` — UUID for marking resolved
- `notes[0].body` — Discussion text with severity prefix
- `resolved` — Current resolution status
- `resolvable` — Can be marked as resolved

### 2. Parse & Prioritize

Extract criticality from discussion body prefixes:

```python
discussions = [
  {"id": "abc", "body": "**BLOCKING** — line 20...", "priority": 1},
  {"id": "def", "body": "**Minor** — shell.md...", "priority": 2},
  {"id": "ghi", "body": "**Enhancement** — files...", "priority": 3},
]

# Sort by priority
sorted_discussions = sorted(discussions, key=lambda d: d['priority'])
```

Priority mapping:
- `**BLOCKING**` → Priority 1 (must fix before merge)
- `**Minor**` → Priority 2 (quality improvement)
- `**Enhancement**` → Priority 3 (future work)

### 3. Present Selection Interface

Show prioritized list with checkboxes:

```
📋 Merge Request !3: feat: agentic scaffolding — 5 findings

[✓] BLOCKING (1)
  ☐ prompts/implement/implement-feature.prompt.md:20
    Stray backtick breaks numbered list

[✓] Minor (2)
  ☐ instructions/languages/shell.md
    Add testing section (shellcheck, bats, shunit2)
  
  ☐ prompts/plan/plan-feature.prompt.md:24
    Standardize output path to .context/PLAN.md

[✓] Enhancement (1)
  ☐ All instruction/prompt files
    Add cross-reference links for discoverability

Which discussion would you like to resolve first?
```

Allow user to:
- Select by checkbox (one at a time)
- Filter by criticality: `criticality:blocking`
- Search by file: `file:shell.md`
- View resolved vs. unresolved: `resolved:false`

### 4. Analyze Selected Discussion

Extract from discussion body:

```python
discussion_body = """**Minor** — instructions/languages/shell.md

Shell guide lacks a testing section. For consistency with Python and Go guides,
add guidance on:
- shellcheck for linting
- bats or shunit2 for unit testing
- Test coverage targets (align with 80% standard)
"""

# Parse:
criticality = "Minor"
file_path = "instructions/languages/shell.md"
problem = "Missing testing section"
suggested_improvements = ["shellcheck", "bats/shunit2", "80% coverage target"]
```

### 5. Determine Required Skill

Map issue type to skill:

| Issue Type | Primary Skill | Supporting |
|-----------|---------------|-----------|
| Syntax error | None (edit directly) | code-reviewer for verification |
| Missing test section | test-master | (language-specific) |
| Documentation gap | tech-explainer | code-reviewer |
| Code quality | code-reviewer | (language-specific) |
| Security issue | security-reviewer | code-reviewer |
| Architecture | cloud-architect | tech-explainer |
| Configuration | devops-engineer | (language-specific) |
| Best practices | python-pro, cli-developer, etc. | code-reviewer |

Reference [instructions/review/implement-review-discussions.md](../../instructions/review/implement-review-discussions.md) for complete mapping.

### 6. Implement Fix

Using identified skill(s):

```python
# Example: Add testing section to shell.md

# 1. Read file
shell_guide = read_file("instructions/languages/shell.md")

# 2. Identify insertion point (after "Error Handling" or appropriate section)

# 3. Use test-master skill to generate content
testing_section = """
## Testing

### Linting

Use **shellcheck** for static analysis:

```bash
shellcheck script.sh
# Or enable in CI: shellcheck *.sh
```

### Unit Testing

For shell script unit tests, use:
- **bats** — Bash Automated Testing System (recommended)
- **shunit2** — Legacy shell unit testing

Example with bats:

```bash
# test_handler.bats
@test "handler returns status 0 on success" {
  run ./handler.sh "valid-input"
  assert_equal "$status" 0
}
```

### Coverage

Target **80% code coverage** (aligned with Python/Go standards).
"""

# 4. Insert section
modified_guide = insert_after_section("Error Handling", testing_section)

# 5. Verify formatting
verify_markdown_linting(modified_guide)
```

### 7. Commit Changes

Use conventional commits with severity prefix:

```bash
# For BLOCKING/Minor (must fix):
git add instructions/languages/shell.md
git commit -m "docs(instructions): add testing section to shell guide

- Add shellcheck linting guidance
- Add bats unit testing examples
- Set 80% coverage target for consistency

Resolves MR !3 discussion on shell testing coverage."

# For Enhancement (nice-to-have):
git commit -m "docs(instructions): add cross-reference links

- Link clean-code.md to language guides
- Link prompts to relevant instruction files

Improves discoverability across documentation."
```

### 8. Mark Discussion Resolved

Post follow-up note with completion status:

```python
gitlab_merge_request_discussion_note_add(
  discussionId="def456",
  mergeRequestIid=3,
  projectId="lars.juetten/agents",
  body="""✅ **Resolved**

Fix committed as: a1b2c3d

**Changes made:**
- Added "Testing" section with:
  - shellcheck for linting
  - bats unit testing examples
  - 80% coverage target

**Verification:**
- Markdown linting passed
- Consistent with Python and Go guides
- No formatting issues

Ready for review."""
)
```

### 9. Iterate

Return to Step 3; user selects next discussion.

## Criticality-Driven Workflow

### BLOCKING Issues

**Must fix before merge.**

Workflow:
1. List discussions filtered by `criticality:blocking`
2. Implement immediately
3. Run full test suite to verify
4. Commit and mark resolved
5. Do NOT proceed to Minor issues until all BLOCKING fixed

Example:
```
BLOCKING — Syntax error blocks template rendering
→ Fix immediately (1-2 min)
→ Verify template parses
→ Push and mark resolved
```

### Minor Issues

**Improves quality; can merge with agreement to defer.**

Workflow:
1. List discussions filtered by `criticality:minor`
2. Batch by file for efficiency
3. Implement with appropriate skill
4. Verify no regressions
5. Mark resolved or defer if time-constrained

Example:
```
Minor — Add testing section
→ Use test-master skill
→ Generate content aligned with Python/Go guides
→ Verify markdown format
→ Push and mark resolved
```

### Enhancement Issues

**Nice-to-have; typically post-merge.**

Workflow:
1. List discussions filtered by `criticality:enhancement`
2. Consider for next feature cycle
3. Batch with related improvements
4. Implement as separate PR if complex

Example:
```
Enhancement — Add cross-reference links
→ Could be merged with this PR or deferred
→ Use tech-explainer skill for link prose
→ Group with other discoverability improvements
```

## API Reference

### List Discussions

```python
gitlab_merge_request_discussion_list(
  mergeRequestIid: int,
  projectId: str | int,
  page: int = 1,
  per_page: int = 20
)
```

Returns: `List[Discussion]` with fields:
- `id` — Discussion ID (UUID)
- `notes[0].body` — First note text
- `resolvable` — Can be marked resolved
- `resolved` — Is resolved

### Add Resolution Note

```python
gitlab_merge_request_discussion_note_add(
  discussionId: str,
  mergeRequestIid: int,
  projectId: str | int,
  body: str  # Markdown
)
```

Returns: Note object confirming addition.

Full reference: [instructions/review/telecontext-gitlab-workflow.md](../../instructions/review/telecontext-gitlab-workflow.md)

## Search Filter Examples

Filter discussions by criteria:

```
criticality:blocking
→ Show only BLOCKING discussions (must fix)

criticality:minor,enhancement
→ Show Minor and Enhancement (hide BLOCKING)

file:shell.md
→ Issues affecting shell.md

line:20
→ Issues at line 20

resolved:false
→ Show only unresolved discussions

criticality:blocking file:src/
→ BLOCKING issues in src/ directory
```

## Workflow Tips

1. **Start with BLOCKING** — Blocks MR approval; fix first
2. **Verify each fix** — Run linters/tests before marking resolved
3. **Link to commit** — Include SHA in resolution note for traceability
4. **Use appropriate skills** — Don't skip skill determination
5. **Commit frequently** — One fix per commit for clarity
6. **Batch by file** — Implement multiple Minor fixes in same file together
7. **Document rationale** — Explain why in commit message

## Related Skills & Resources

- [telecontext-gitlab-review](../telecontext-gitlab-review/SKILL.md) — Posting reviews
- [code-reviewer](../code-reviewer/SKILL.md) — Analyzing issues
- [test-master](../test-master/SKILL.md) — Test-related fixes
- [tech-explainer](../tech-explainer/SKILL.md) — Documentation improvements
- [python-pro](../python-pro/SKILL.md), [cli-developer](../cli-developer/SKILL.md) — Language-specific fixes

Instruction guides:
- [instructions/review/implement-review-discussions.md](../../instructions/review/implement-review-discussions.md)
- [instructions/review/telecontext-gitlab-workflow.md](../../instructions/review/telecontext-gitlab-workflow.md)
- [prompts/review/implement-mr-discussions.prompt.md](../../prompts/review/implement-mr-discussions.prompt.md)

## Example Session

**User:** "Implement the review findings from MR !3"

**Agent:**
1. ✅ Fetch: `gitlab_merge_request_discussion_list(3, "lars.juetten/agents")`
2. ✅ Parse: Extract 5 discussions with severity levels
3. ✅ Prioritize: 1 BLOCKING + 2 Minor + 1 Enhancement + 1 other
4. ✅ Present: Checkbox UI with prioritized list
5. ⏳ User selects: "BLOCKING — Remove backtick from line 20"
6. ✅ Analyze: Syntax fix needed
7. ✅ Implement: Edit line 20, remove backtick
8. ✅ Commit: `fix(prompts): remove stray backtick`
9. ✅ Resolve: Post note with commit SHA
10. ⏳ User selects: "Minor — Add testing section to shell.md"
11. ✅ Analyze: Documentation enhancement needed
12. ✅ Skill: test-master for testing section
13. ✅ Implement: Generate content, insert in guide
14. ✅ Commit: `docs(instructions): add testing section`
15. ✅ Resolve: Post note with verification
16. ⏳ User selects: "Enhancement — Add cross-links"
17. ✅ Defer: "Let's handle this post-merge"

**Result:** MR ready for approval with all BLOCKING fixed and Minor issues resolved.
