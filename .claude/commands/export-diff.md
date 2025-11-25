---
description: Show git diff of changed files for review
---

Display the git diff of all changed files for review before committing.

Steps:
1. Check git status to show what files have changed
2. Run `git diff HEAD` to show all changes (both staged and unstaged)
3. Provide a summary of the changes shown
4. If no changes exist, inform the user

This helps review all modifications before creating a commit.
