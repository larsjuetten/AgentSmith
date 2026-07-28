# Implement Review Discussion Findings

Workflow for resolving code review feedback from GitLab merge request discussions. Source of truth is the MR discussions posted via Telecontext-Gitlab MCP.

⚠️ **Critical:** Discussion resolution MUST be done **manually by humans** in the GitLab UI. This instruction provides the workflow for implementing fixes, but marking discussions as "Resolved" is always a manual action that cannot be automated.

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

#### 1a. Check Discussion Resolution Status

Each discussion has a `resolved` field indicating completion status:

```python
for discussion in discussions:
  discussion_id = discussion['id']
  is_resolved = discussion['resolved']  # Boolean
  is_resolvable = discussion['resolvable']  # Can be marked resolved
  
  # Skip already-resolved discussions
  if is_resolved:
    print(f"✓ Discussion {discussion_id} already resolved")
    continue
  
  # Process unresolved discussions
  print(f"○ Discussion {discussion_id} needs resolution")
```

**Status indicators:**
- `resolved: true` — Discussion already marked as complete (skip it)
- `resolved: false` — Requires implementation and resolution note
- `resolvable: true` — Can be marked resolved via API
- `resolvable: false` — Cannot be marked resolved (informational only)

#### 1b. Read Full Discussion Thread

A discussion may contain multiple notes (thread). Always read the full conversation:

```python
discussion = {
  'id': 'abc123',
  'resolved': false,
  'notes': [
    {
      'id': 1,
      'author': {'name': 'Reviewer'},
      'body': '**BLOCKING** — line 20: Remove stray backtick',
      'created_at': '2026-07-28T10:00:00Z'
    },
    {
      'id': 2,
      'author': {'name': 'Author'},
      'body': 'Working on this now',
      'created_at': '2026-07-28T10:15:00Z'
    },
    {
      'id': 3,
      'author': {'name': 'Reviewer'},
      'body': 'Also need to verify template rendering',
      'created_at': '2026-07-28T10:30:00Z'
    }
  ]
}

# Extract severity from FIRST note (initial feedback)
initial_feedback = discussion['notes'][0]['body']
severity = extract_severity(initial_feedback)  # e.g., "BLOCKING"

# Scan ALL notes for additional context or updated requirements
for note in discussion['notes']:
  if 'also need to verify' in note['body'].lower():
    print("Additional verification required")
  if 'resolved' in note['body'].lower() or 'done' in note['body']:
    print("Author may have already started work")
```

**Why check full thread:**
- Reviewers often add clarifications or additional requirements
- Author may have started work (mentioned in replies)
- May contain verification steps or acceptance criteria
- Helps avoid duplicate work or missed context

**When implementing:**
- Address primary issue from first note
- Verify any additional requirements from follow-up notes
- Test verification steps mentioned in thread
- Reference entire discussion in commit message

### Step 2: Parse and Prioritize

Filter and analyze discussion bodies to extract criticality from prefix:

```python
# Filter out resolved discussions
unresolved = [d for d in discussions if not d['resolved']]

# Extract severity from first note of each unresolved discussion
for discussion in unresolved:
  initial_note = discussion['notes'][0]['body']
  severity = extract_severity(initial_note)
  discussion['severity'] = severity  # BLOCKING, Minor, or Enhancement
```

Criticality levels:

- **BLOCKING** — Must fix before merge (blocks MR approval)
- **Minor** — Improves code quality; can defer or merge with agreement
- **Enhancement** — Nice-to-have; typically post-merge

Sort **unresolved** discussions by criticality:

```
1. All BLOCKING discussions (sorted by file, then line number)
2. All Minor discussions (sorted by file, then line number)
3. All Enhancement discussions
```

**Status tracking:**
- ✓ Display only `resolved: false` discussions
- Skip `resolved: true` (already done, no action needed)
- Count resolution progress: "3 resolved, 2 remaining" for user visibility

### Step 3: Present Selection to User

Display prioritized **unresolved** discussions with checkbox interface:

```
📋 Merge Request !3: feat: agentic scaffolding
   Status: 3 resolved ✓ | 2 remaining

[✓] BLOCKING — prompts/implement/implement-feature.prompt.md line 20
    Stray backtick breaks numbered list
    ⟳ 3 notes in thread (read full context)

[ ] Minor — instructions/languages/shell.md
    Add testing section
    ⟳ 2 notes in thread (reviewer added clarifications)

[ ] Minor — prompts/plan/plan-feature.prompt.md line 24
    Standardize output path
    ⟳ 1 note (straightforward)

[ ] Enhancement — All files
    Add cross-reference links
    ⟳ 4 notes in thread (scope discussion ongoing)

─────────────────────────────────────

Resolved discussions (skip these):
✓ instructions/general/clean-code.md — "Fix formatting"
```

**Display elements:**
- ✓ Resolution status counter ("3 resolved | 2 remaining")
- ⟳ Note count indicator (shows if thread has clarifications)
- ○ Only show unresolved discussions for selection
- ✓ Optionally list resolved discussions for reference

Prompt: "Which unresolved discussion would you like to implement?"

**Optional search filters:**
- Show only BLOCKING discussions: `criticality:blocking`
- Show only Minor: `criticality:minor`
- Show file-specific: `file:shell.md`
- Show by line: `line:20`
- Show with multiple notes: `notes:>2` (complex discussions)

### Step 4: Resolve Selected Discussion

Once user selects a discussion:

#### 4a. Analyze the Issue

Read the **full discussion thread** (all notes) to extract:
- **File path** — Where to make the change
- **Problem** — What's wrong (from initial feedback)
- **Suggested fix** — Recommended solution (if provided)
- **Context** — Why it matters
- **Additional requirements** — Clarifications or verification steps from follow-up notes
- **Implementation status** — Whether author already started work (check thread replies)

**Example analysis:**

```
Initial feedback (note 1):
  "**BLOCKING** — instructions/languages/shell.md
   Missing testing section for consistency with Python guide"

Follow-up clarification (note 2):
  "Please include shellcheck, bats, and coverage targets (80% minimum)"

Implementation note (note 3):
  "Started work: added shellcheck section, working on bats examples"
```

From full thread, you determine:
- ✓ What to implement (testing section with specific tools)
- ✓ Any additional context (why 80%? consistency requirement)
- ✓ Work already done (shellcheck already done, finish bats)
- ✓ Reviewer verification expectations (must have shellcheck, bats, coverage)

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

#### 4e. Post Completion Note (Author Must Manually Resolve)

After implementing and committing the fix, **post a completion note** to update the reviewer:

```
gitlab_merge_request_discussion_note_add(
  discussionId: "<from step 1>",
  mergeRequestIid: 3,
  projectId: "lars.juetten/agents",
  body: """✅ **Addressed** — Fix committed as: 697452e

**Changes made:**
- Removed stray backtick from line 20
- Verified template renders correctly

**Verification (from full discussion thread):**
- ✓ Template parsing confirmed
- ✓ No formatting regressions
- ✓ Ready for reviewer verification

Addresses all points from discussion (3 notes reviewed).

**Manual action required:** Please review and mark as resolved in GitLab UI."""
)
```

**Important:** Discussion resolution MUST be done manually by the reviewer or author in the GitLab UI:

```
1. Open the merge request
2. Navigate to the discussion tab
3. Read the completion note confirming fix is implemented
4. Review the committed changes in the diff
5. Click "Resolve discussion" button manually
```

**Why manual resolution:**
- ✓ Reviewer can verify the fix addresses all points before marking resolved
- ✓ Prevents accidental marking of incomplete discussions
- ✓ Creates explicit audit trail of reviewer approval
- ✓ Ensures human judgment on solution adequacy
- ✓ Maintains discussion history for future reference

**Include full discussion context in note:**

When posting completion, reference **all notes** in the thread:

```
✅ **Addressed**

Fix committed as: a1b2c3d

**Addressed from discussion thread:**
- Initial feedback (note 1): Stray backtick on line 20
- Clarification (note 2): Verify template parsing
- Verification step (note 3): Run linters before completion

**Actions taken:**
1. Removed backtick
2. Ran markdown linting
3. Verified template structure

Ready for manual review and resolution.

### Step 5: Iterate to Next Discussion

After posting completion note:

1. **Reviewer manually marks discussion resolved** in GitLab UI (required)
2. Once marked resolved by reviewer, proceed to next unresolved discussion
3. Repeat Steps 3-5 for remaining discussions, prioritizing by criticality

**Workflow:**
```
Author: Implement fix → Commit → Post completion note
        ↓
Reviewer: Review code + completion note → Manually click "Resolve discussion"
        ↓
Author: Check for resolved status → Move to next discussion
```

**Do NOT attempt to programmatically mark discussions as resolved** — this must always be done manually by the reviewer or author in the GitLab UI to ensure proper oversight.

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

**Discussion object:**
- `id` — Discussion UUID (use for notes)
- `resolved` — Boolean indicating resolution status
  - `true` — Already marked resolved (skip it)
  - `false` — Requires implementation
- `resolvable` — Boolean; can be marked resolved via API
- `notes` — Array of discussion notes (thread messages)
  - `notes[0]` — Initial feedback (contains severity prefix)
  - `notes[1..N]` — Follow-up clarifications and replies
- `author` — User who started discussion
- `created_at` — Timestamp of initial feedback

**Full discussion structure:**
```python
discussion = {
  'id': 'abc123uuid',
  'resolved': False,  # ← Check this to skip resolved discussions
  'resolvable': True,
  'notes': [
    {
      'id': 1,
      'body': '**BLOCKING** — Problem statement',
      'author': {'name': 'Reviewer'},
      'created_at': '2026-07-28T10:00:00Z'
    },
    {
      'id': 2,
      'body': 'Additional clarification',
      'author': {'name': 'Reviewer'},
      'created_at': '2026-07-28T10:15:00Z'
    }
  ]
}

# Always check full thread:
severity = extract_severity(discussion['notes'][0]['body'])
clarifications = [n['body'] for n in discussion['notes'][1:]]
```

### Add Follow-Up Note

```
gitlab_merge_request_discussion_note_add(
  discussionId: "<from list>",
  mergeRequestIid: <number>,
  projectId: <string or number>,
  body: "Completion message with commit ref"
)
```

Use to confirm fix is done, referencing **full discussion thread context** and all addressed requirements.

### Filter Unresolved Discussions

```python
# Get only discussions that need implementation
unresolved_discussions = [
  d for d in all_discussions
  if d['resolved'] == False
]

print(f"Total: {len(all_discussions)}")
print(f"Resolved: {sum(1 for d in all_discussions if d['resolved'])}")
print(f"Remaining: {len(unresolved_discussions)}")
```

**Important note on `resolved` field:**

The `resolved` field is **set manually by humans in the GitLab UI**:
- `resolved: false` → Author has not yet marked as resolved (may be awaiting reviewer feedback)
- `resolved: true` → Reviewer or author manually clicked "Resolve discussion" in GitLab
- Do NOT programmatically change `resolved` status — always require manual action

### Full Reference

See [telecontext-gitlab-workflow.md](./telecontext-gitlab-workflow.md) for complete API details and tool parameters.

## Manual Resolution Requirement

⚠️ **CRITICAL:** Discussion resolution must ALWAYS be done manually in the GitLab UI.

### Why Manual Resolution

1. **Human Oversight** — Reviewer ensures fix actually addresses the feedback
2. **Quality Gate** — Prevents marking incomplete or inadequate solutions as done
3. **Audit Trail** — Creates explicit record of reviewer approval
4. **Future Reference** — Maintains discussion history for context

### How to Manually Resolve

1. Open the merge request in GitLab
2. Navigate to **Discussions** tab
3. Read implementation note with commit SHA
4. Review the actual code changes in the diff
5. Verify the fix addresses all points from the full discussion thread
6. Click **"Resolve discussion"** button
7. Status changes from ○ Unresolved to ✓ Resolved

### Automation Boundaries

**What agents CAN do:**
- ✓ Implement the fix
- ✓ Commit the change
- ✓ Post completion note with commit SHA
- ✓ Link to full discussion context

**What humans MUST do:**
- ✓ Review the completion note
- ✓ Review the actual code diff
- ✓ Verify the fix is adequate
- ✓ Manually click "Resolve discussion" in GitLab UI

### Checking Resolution Status

After posting completion note, periodically check if reviewer has resolved:

```python
# Fetch latest discussion state
discussion = gitlab_merge_request_discussion_list(...)

if discussion['resolved']:
  print("✓ Discussion manually resolved by reviewer")
  # Proceed to next unresolved discussion
else:
  print("○ Awaiting manual resolution by reviewer")
  # Wait for reviewer action or check completion note for feedback
```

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

### 5. Post Completion Note
```
gitlab_merge_request_discussion_note_add(
  discussionId="abc123",
  mergeRequestIid=3,
  projectId="lars.juetten/agents",
  body="""✅ **Addressed** — Fix committed as: 697452e

Removed stray backtick from line 20. Template now parses correctly.

⚠️ **Manual action required:** Please review and mark as resolved in GitLab UI."""
)
```

### 6. Reviewer Manually Resolves
- Reviewer opens MR !3 in GitLab
- Reads completion note with commit SHA
- Reviews the diff change
- Clicks "Resolve discussion" button manually
- Status changes from "Unresolved" to "Resolved"

### 7. Move to Next Discussion
- Author checks for next unresolved discussion
- Repeats workflow for MINOR issues
- Then proceeds to ENHANCEMENT items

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
