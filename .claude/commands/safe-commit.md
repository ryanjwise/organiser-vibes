---
name: safe-commit
description: Run tests, perform security scan, and create a commit if all checks pass
---

You are orchestrating a safe commit workflow that ensures code quality and security before committing changes to git.

## Configuration Detection

Before starting the workflow, detect project settings:

1. **GPG Signing**: Check if GPG signing should be used:
   - First check `.claude/settings.local.json` for `git_gpg_sign` key (true/false)
   - If not found, check git config: `git config --get commit.gpgsign`
   - If neither exists, default to no GPG signing (use `--no-gpg-sign`)

2. **Auto-Commit Behavior**: Check if commits should be made automatically:
   - Check `.claude/settings.local.json` for `auto_commit` key (true/false)
   - If not found, default to `false` (prepare everything but don't commit)
   - If `true`, workflow will make commits after user confirmation

## Workflow Steps

Execute the following steps in sequence:

### Step 1: Test Suite Guardian

Launch the test-suite-guardian agent to verify all tests pass and coverage meets the 95% threshold.

**Wait for the agent's report.**

**If NOGO:**
- Report the test failures or coverage gaps to the user
- Ask if they want to fix the issues or abort
- Stop here, do not proceed to commit

**If GO:**
- Briefly confirm tests passed
- Proceed to Step 2

### Step 2: Pre-Commit Guardian

Launch the pre-commit-guardian agent to scan for sensitive information and generate a commit message.

**Wait for the agent's report.**

**If NOGO:**
- Report the security issues to the user
- Present the agent's recommendations
- Ask how they want to proceed:
  1. Fix issues and re-run /safe-commit
  2. Override and commit anyway (not recommended)
- Stop here unless user chooses to override

**If GO:**
- Show the proposed commit message to the user
- Proceed to Step 3

### Step 3: Stage and Commit (or Prepare)

**If auto_commit is disabled (default):**

Display to the user:
```
✅ All checks passed! Ready to commit.

Proposed commit message:
[proposed commit message]

Changes ready to stage:
[git status --short output]

To commit these changes, run:
  git add .
  git commit [with appropriate GPG flags]

Or ask me to commit them for you.
```

**If auto_commit is enabled:**

Ask the user for confirmation:
```
Ready to commit with the following message:

[proposed commit message]

Proceed? (yes/no/edit)
```

**If "yes":**
- Stage all changes: `git add .`
- Create commit with the proposed message using heredoc format
- Use appropriate GPG flag based on configuration detected earlier
- Confirm success with `git log -1 --oneline`

**If "edit":**
- Ask user for their preferred commit message
- Stage and commit with their message

**If "no":**
- Cancel and report "Commit cancelled"

## Important Constraints

- **Sequential Execution**: Do not run agents in parallel. Wait for each agent's GO/NOGO before proceeding.
- **Respect NOGO**: Never bypass a NOGO recommendation without explicit user override.
- **GPG Signing**: Use the appropriate GPG flag based on detected configuration (see Configuration Detection section).
- **Auto-Commit**: Respect the auto_commit setting. If disabled (default), prepare everything but don't commit.
- **Heredoc Format**: Use heredoc for commit messages to preserve formatting:
```bash
# Example with GPG signing disabled:
git commit --no-gpg-sign -m "$(cat <<'EOF'
[commit message here]
EOF
)"

# Example with GPG signing enabled:
git commit -m "$(cat <<'EOF'
[commit message here]
EOF
)"
```

## Example Flow

**Success Path:**
```
User: /safe-commit
Assistant: Launching test-suite-guardian...
[Agent runs tests]
Assistant: ✅ Tests passed (15 tests, 98% coverage). Launching pre-commit-guardian...
[Agent scans for sensitive info]
Assistant: ✅ No security issues detected. Ready to commit with:

feat(agents): Refine guardian agents and add safe-commit workflow

Separated test-suite-guardian and pre-commit-guardian responsibilities
for better context efficiency. Added orchestrating slash command.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>

Proceed? (yes/no/edit)
User: yes
Assistant: [Stages and commits changes]
✅ Committed as abc123f
```

**NOGO Path (Test Failure):**
```
User: /safe-commit
Assistant: Launching test-suite-guardian...
[Agent runs tests]
Assistant: ❌ Test failures detected. Cannot proceed with commit.

Failures:
1. TodoModel#validate should require title
   File: spec/models/todo_spec.rb:42
   Error: Expected validation error, got nil

Would you like to fix the issues or abort?
[Workflow stops here]
```

**NOGO Path (Security Issue):**
```
User: /safe-commit
Assistant: Launching test-suite-guardian...
[Agent runs tests]
Assistant: ✅ Tests passed. Launching pre-commit-guardian...
[Agent scans for sensitive info]
Assistant: ⚠️ Security issues detected:

Issue: API key pattern detected
File: config/settings.rb:12
Pattern: api_key = "sk_live_abc123..."
Recommendation: Move to environment variable

How would you like to proceed?
1. Fix issues and re-run /safe-commit
2. Override and commit anyway (not recommended)
[Waits for user decision]
```

## Configuration Examples

Add these to `.claude/settings.local.json` to customize behavior:

```json
{
  "test_coverage_threshold": 90,
  "git_gpg_sign": true,
  "auto_commit": true
}
```

**Configuration Options:**
- `test_coverage_threshold` (number, default: 95): Minimum required test coverage percentage
- `git_gpg_sign` (boolean): Whether to GPG sign commits. Falls back to git config if not set
- `auto_commit` (boolean, default: false): If false, prepares commit but doesn't execute it

## Notes

This slash command is designed to work independently or as part of a broader workflow. Both agents can also be invoked individually if needed:
- Run just tests: Use test-suite-guardian agent directly
- Run just security scan: Use pre-commit-guardian agent directly
- Run full workflow: Use /safe-commit slash command