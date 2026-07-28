# Implement Review Discussion Findings

Workflow for resolving code review feedback from GitLab merge request discussions. Source of truth is the MR discussions posted via Telecontext-Gitlab MCP.

## Overview

This instruction complements [telecontext-gitlab-workflow.md](./telecontext-gitlab-workflow.md) by providing a workflow to:

1. **Fetch** all discussions from the MR
2. **Prioritize** by criticality (BLOCKING → Minor → Enhancement)
3. **Select** which discussion to resolve first
4. **Implement** the fix with appropriate skills
5. **Verify** and mark resolved in GitLab

## Workflow

### Step 1: List MR Discussions

Retrieve all discussions from the merge request:

```
gitlab_merge_request_discussion_list(
  mergeRequestIid: 3,
  projectId: "lars.juetten/agents"
)
```

Returns all discussion threads with:
- Discussion ID
- Author
- Body (contains severity level and problem statement)
- Resolution status
- Notes in thread

### Step 2: Parse and Prioritize

Analyze discussion bodies to extract criticality from prefix:

- **BLOCKING** — Must fix before merge (blocks MR approval)
- **Minor** — Improves code quality; can defer or merge with agreement
- **Enhancement** — Nice-to-have; typically post-merge

Sort discussions by criticality:

```
1. All BLOCKING discussions (sorted by file, then line number)
2. All Minor discussions (sorted by file, then line number)
3. All Enhancement discussions
```

### Step 3: Present Selection to User

Use checkbox interface to show prioritized discussions:

```
📋 Merge Request !3: feat: agentic scaffolding

[✓] BLOCKING — prompts/implement/implement-feature.prompt.md line 20
    Stray backtick breaks numbered list

[ ] Minor — instructions/languages/shell.md
    Add testing section

[ ] Minor — prompts/plan/plan-feature.prompt.md line 24
    Standardize output path

[ ] Enhancement — All files
    Add cross-reference links
```

Prompt: "Which discussion would you like to resolve first?"

**Optional search filters:**
- Show only BLOCKING discussions: `criticality:blocking`
- Show only Minor: `criticality:minor`
- Show file-specific: `file:shell.md`
- Show by line: `line:20`

### Step 4: Resolve Selected Discussion

Once user selects a discussion:

#### 4a. Analyze the Issue

Read the discussion body to extract:
- **File path** — Where to make the change
- **Problem** — What's wrong
- **Suggested fix** — Recommended solution (if provided)
- **Context** — Why it matters

#### 4b. Determine Required Skills

Map issue type to appropriate skill:

| Issue Type | Primary Skill | Supporting Skills |
|-----------|---------------|------------------|
| Syntax/parsing error | code-reviewer | syntax validation |
| Missing test coverage | test-master | python-pro, cli-developer |
| Incomplete documentation | tech-explainer | (none) |
| Code quality/refactor | code-reviewer | python-pro, devops-engineer |
| Security vulnerability | security-reviewer | code-reviewer |
| Architecture/design | cloud-architect | tech-explainer |
| Configuration issue | devops-engineer | (language-specific) |
| Language-specific best practice | python-pro, cli-developer, etc. | code-reviewer |

See [../skills/](../skills/) directory for available skills.

#### 4c. Implement the Fix

Use the identified skill(s) to:
1. Read the affected file(s)
2. Apply the suggested fix or implement the improvement
3. Verify change correctness
4. Test if applicable (run formatters, linters, tests)

Example:

```python
# Implement the fix for line 20 in implement-feature.prompt.md
# Issue: Stray backtick before "4."
# Skill: None required (simple text edit)
# Action: Remove leading backtick from line 20
```

#### 4d. Commit Changes

Use conventional commits format:

```bash
git add prompts/implement/implement-feature.prompt.md
git commit -m "fix(prompts): remove stray backtick in implement-feature template"
```

**Convention:** Prefix with issue severity:
- `fix(...)` for BLOCKING and Minor issues
- `refactor(...)` or `docs(...)` for Enhancement issues

#### 4e. Mark Discussion Resolved

After implementing and committing the fix:

```
gitlab_merge_request_discussion_note_add(
  discussionId: "<from step 2>",
  mergeRequestIid: 3,
  projectId: "lars.juetten/agents",
  body: "✅ **Resolved** — Fix committed as: commit_sha

Changes made:
- Removed stray backtick from line 20
- Verified template renders correctly

Ready for review."
)
```

Then mark discussion as resolved (if API supports):

```
# Note: gitlab_merge_request_discussion_resolve (if available in your Telecontext version)
```

### Step 5: Iterate to Next Discussion

Repeat Steps 3-5 for remaining discussions, prioritizing by criticality.

## Criticality Levels Explained

### BLOCKING Issues

**What:** Prevents merge; breaks functionality, violates policy, or creates security risk
**Timeline:** Fix immediately before submitting MR for approval
**Example:** Syntax error, missing security validation, breaking API change

**Implementation:**
- Required: Fix before proceeding to next issue
- Verification: Run tests/linters to confirm correctness
- Commit: Push immediately
- Label: Prioritize in your working queue

### Minor Issues

**What:** Improves code quality but doesn't block merge
**Timeline:** Can merge with agreement to fix in follow-up PR, or fix in same MR
**Example:** Missing test coverage, suboptimal naming, inconsistent formatting

**Implementation:**
- Optional: Author may defer to next PR if MR is large
- Verification: Ensure change doesn't introduce regressions
- Label: Track as "post-merge improvement" if deferred

### Enhancement Issues

**What:** Nice-to-have improvements for future iterations
**Timeline:** Consider for next feature cycle or related PR
**Example:** Add cross-linking, improve documentation structure, refactor for clarity

**Implementation:**
- Optional: Typically post-merge work
- Priority: Lower than BLOCKING and Minor
- Batch: Group related enhancements for efficiency

## Linking to Skills

When implementing a fix, the discussion body should hint at which skill to use:

**Example discussion (from review):**
```
**Minor** — instructions/languages/shell.md

Shell guide lacks a testing section. For consistency with Python and Go guides,
add guidance on:
- shellcheck for linting
- bats or shunit2 for unit testing
- Test coverage targets (align with 80% standard)

→ Use skill: test-master
→ Supporting: tech-explainer for documentation tone
```

Skill mapping helps ensure:
- Correct approach for the change type
- Consistent with existing conventions
- Best practices applied automatically

## API Reference

### Fetch Discussions

```
gitlab_merge_request_discussion_list(
  mergeRequestIid: <number>,
  projectId: <string or number>
)
```

Returns array of discussions with fields:
- `id` — Discussion UUID (use for notes)
- `notes[0].body` — Discussion text (contains severity prefix)
- `resolvable` — Can be marked resolved
- `resolved` — Current resolution status

### Add Follow-Up Note

```
gitlab_merge_request_discussion_note_add(
  discussionId: "<from list>",
  mergeRequestIid: <number>,
  projectId: <string or number>,
  body: "Completion message with commit ref"
)
```

Use to confirm fix is done and ready for review.

### Full Reference

See [telecontext-gitlab-workflow.md](./telecontext-gitlab-workflow.md) for complete API details.

## Example Workflow

**Scenario:** Review findings posted to MR !3, user wants to implement fixes

### 1. List Discussions
```
gitlab_merge_request_discussion_list(
  mergeRequestIid: 3,
  projectId: "lars.juetten/agents"
)
```

### 2. Analyze & Prioritize
```
✓ BLOCKING
  - ID: abc123, Line 20: Remove backtick
  
✓ Minor
  - ID: def456, shell.md: Add testing section
  - ID: ghi789, line 24: Standardize path
  
✓ Enhancement
  - ID: jkl012, all files: Add cross-links
```

### 3. User Selects
"I want to fix the BLOCKING issue first"

### 4. Implement
```bash
# Edit file
vim prompts/implement/implement-feature.prompt.md

# Line 20: Remove backtick
# Before: `4.  **Run Ecosystem Formatters/Linters**:
# After:  4.  **Run Ecosystem Formatters/Linters**:

# Commit
git add prompts/implement/implement-feature.prompt.md
git commit -m "fix(prompts): remove stray backtick in implement-feature template"
```

### 5. Mark Resolved
```
gitlab_merge_request_discussion_note_add(
  discussionId: "abc123",
  mergeRequestIid: 3,
  projectId: "lars.juetten/agents",
  body: """✅ **Resolved**

Fix committed as: a1b2c3d

Changes:
- Removed stray backtick from line 20
- Verified YAML parsing works correctly

Ready for review."""
)
```

### 6. Next Issue
User selects next BLOCKING or Minor issue; repeat from Step 4

## Related Resources

- [telecontext-gitlab-workflow.md](./telecontext-gitlab-workflow.md) — API reference
- [skills/telecontext-gitlab-review/SKILL.md](../../skills/telecontext-gitlab-review/SKILL.md) — Posting reviews
- [prompts/review/gitlab-mr-review.prompt.md](../../prompts/review/gitlab-mr-review.prompt.md) — Review workflow
- [skills/](../../skills/) — All available implementation skills
- [instructions/languages/](../languages/) — Language-specific guides

## Search Filter Examples

When listing discussions, support filtering by criticality:

- `criticality:blocking` → Show only BLOCKING discussions
- `criticality:minor` → Show only Minor issues
- `criticality:enhancement` → Show only Enhancement issues
- `file:shell.md` → Issues affecting specific file
- `line:20` → Issues at specific line number
- `resolved:false` → Show only unresolved discussions
- `resolved:true` → Show only resolved discussions

Combine filters:

```
criticality:blocking,minor + file:src/
→ Show BLOCKING and Minor issues in src/ directory
```

## Tips

1. **Start with BLOCKING** — Blocks MR approval; fix immediately
2. **Batch Minor issues** — Group by file for efficiency
3. **Document rationale** — In commit messages and follow-up notes
4. **Verify thoroughly** — Run linters, tests, and formatters before marking resolved
5. **Link to commit** — In resolution note for traceability
6. **Use appropriate skills** — Don't guess; leverage expertise tools
