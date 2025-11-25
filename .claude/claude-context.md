# Claude Context - Organiser Project

This file contains project-specific context, environment details, and conventions that Claude should be aware of.

## Environment Setup

### Version Control
- **GPG Signing:** Disabled for this directory. Always use `--no-gpg-sign` flag with git commits.
- **Ruby Version:** 3.3.6 managed via asdf (see `.tool-versions`)

### Development Preferences
- **Dependency Management:** Add gems to Gemfile only when actually needed, not preemptively
- **Commit Style:** Use conventional commit messages with clear descriptions

## Project Overview

**Purpose:** Explore Claude Code features through building a practical TUI todo list application

**Architecture:** MVC pattern with:
- Models: Business logic and data management
- Views: TUI presentation using TTY ecosystem
- Controllers: Application flow control

**Tech Stack:**
- Ruby 3.3.6
- SQLite3 for persistence
- TTY ecosystem for terminal UI
- RSpec for testing
- Rubocop for linting

## File References

- `README.md` - General project documentation
- Architecture decisions and patterns will be documented as the project grows

## Working Conventions

1. **Background Commands:** Use `run_in_background: true` for verbose commands (installations, long-running processes)
2. **Progress Tracking:**
   - Use TodoWrite tool for multi-step tasks, mark items completed immediately after finishing
   - Display todos in GitHub-style markdown checkboxes at the start of work
   - Re-display the list when moving between tasks, with completed items marked with `[x]`
   - Keep todos in sequential order
3. **Context Efficiency:** Run independent operations in parallel when possible
4. **Test-Driven Development (TDD):**
   - ALWAYS write tests before implementing new features
   - TDD workflow: Write failing test → Implement feature → Ensure tests pass → Refactor
   - Run tests with: `bundle exec rspec`
   - Test structure:
     - `spec/models/` - Model unit tests
     - `spec/views/` - View tests
     - `spec/controllers/` - Controller integration tests
   - All tests must pass before considering a feature complete
5. **Context Management:**
   - Update this file whenever new conventions, patterns, or important decisions are established
   - Document architectural decisions as they are made
   - Keep file references up to date

---

*Last updated: Added TDD workflow and RSpec testing - 2025-11-25*
