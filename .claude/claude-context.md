# Claude Context - Organiser Project

This file contains project-specific context, environment details, and conventions that Claude should be aware of.

## Environment Setup

### Version Control
- **GPG Signing:** Disabled for this directory. Always use `--no-gpg-sign` flag with git commits.
- **Python Version:** 3.11+ (see `.python-version` and `.tool-versions`)

### Development Preferences
- **Dependency Management:** Add dependencies to pyproject.toml only when actually needed, not preemptively
- **Commit Style:** Use conventional commit messages with clear descriptions

## Project Overview

**Purpose:** Multi-app personal productivity suite built with Python/Textual TUI framework

**Status:** Production-ready Todo app with full CRUD, search, filter, and sort functionality
- Phase 1: Foundation ✅ Complete
- Phase 2: Core CRUD ✅ Complete
- Phase 3: Advanced Features ✅ Complete
- Next: Phase 4 (UX Enhancements) or Phase 5 (Testing & Polish)

**Architecture:** Component-based with reactive state (Textual pattern)
- Models: Business logic and data classes
- Widgets: Self-contained UI components
- Apps: Main application classes with reactive state
- Database: Shared SQLite singleton

**Tech Stack:**
- Python 3.11+
- Textual (TUI framework)
- SQLite3 for persistence
- pytest for testing (57 tests, 100% pass rate)
- ruff for linting/formatting

## File References

- `README.md` - General project documentation and setup instructions
- `main.py` - Application entry point
- `organiser/` - Main Python package
  - `core/` - Shared infrastructure (Database singleton)
  - `apps/todos/` - Todo app implementation
  - `styles/` - Global CSS styles
- `tests/` - Test suite (57 tests covering database and models)
- `pyproject.toml` - Python dependencies and project configuration

## Working Conventions

1. **TUI App Testing - IMPORTANT:**
   - **DO NOT run Textual TUI apps directly in the Claude Code session** (e.g., `python main.py`)
   - Running TUI apps can leave the terminal in a bad state with mouse tracking enabled, causing escape codes to appear
   - Instead: **Ask the user to test the app** in their own terminal
   - For automated testing: Use `timeout` command (e.g., `timeout 3 python main.py`) to verify it launches without errors
   - Tests should be run with pytest, not by launching the full app

2. **Background Commands:** Use `run_in_background: true` for verbose commands (installations, long-running processes)

3. **Progress Tracking:**
   - Use TodoWrite tool for multi-step tasks, mark items completed immediately after finishing
   - Display todos in GitHub-style markdown checkboxes at the start of work
   - Re-display the list when moving between tasks, with completed items marked with `[x]`
   - Keep todos in sequential order

4. **Context Efficiency:** Run independent operations in parallel when possible

5. **Test-Driven Development (TDD):**
   - ALWAYS write tests before implementing new features
   - TDD workflow: Write failing test → Implement feature → Ensure tests pass → Refactor
   - Python tests: Run with `pytest` or `.venv/bin/pytest`
   - Test structure:
     - `tests/apps/todos/` - Todo app tests
     - `tests/core/` - Core infrastructure tests
   - All tests must pass before considering a feature complete
   - Current: 57 tests, 100% pass rate

6. **Context Management:**
   - Update this file whenever new conventions, patterns, or important decisions are established
   - Document architectural decisions as they are made
   - Keep file references up to date

---

*Last updated: Completed migration to Python/Textual, removed all Ruby references - 2025-12-05*
