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

## Textual Patterns & Gotchas

### Thread Safety with DataTable (CRITICAL)

**DataTable is NOT thread-safe.** Calling `clear()`, `add_row()`, or other mutating methods from a background worker via `call_from_thread()` can cause SEGV crashes.

**Solution: Message Passing Pattern**

```python
# 1. Define a custom message
class DataLoaded(Message):
    def __init__(self, data: list[dict]) -> None:
        self.data = data
        super().__init__()

# 2. Worker posts message instead of manipulating UI
@work(thread=True)
def _load_data_worker(self):
    data = self.db.get_data()
    self.post_message(self.DataLoaded(data))  # Thread-safe

# 3. Handler runs on main thread
@on(DataLoaded)
def _handle_data_loaded(self, event: DataLoaded) -> None:
    table = self.query_one(DataTable)
    table.clear()  # Safe - main thread
    for row in event.data:
        table.add_row(...)
```

### Worker Cancellation

Prevent overlapping workers that cause race conditions:

```python
def __init__(self):
    self._load_worker = None

def load_data(self):
    if self._load_worker is not None and self._load_worker.is_running:
        self._load_worker.cancel()
    self._load_worker = self._load_data_worker()
```

### Deferred Focus

Focus calls can fail if the widget isn't ready. Use `call_after_refresh()`:

```python
def _handle_data_loaded(self, event):
    # ... populate table ...
    self.call_after_refresh(self._focus_table)

def _focus_table(self):
    try:
        self.query_one("#my-table").focus()
    except Exception:
        pass  # Widget may not exist
```

### Modal Binding Conflicts

Parent app bindings can interfere with modal bindings. Pattern used in RSS and Routines apps:

1. **Parent bindings:** NO `priority=True`
2. **Modal bindings:** USE `priority=True`
3. **Guard actions:** Check `_on_main_screen()` before parent actions

```python
# Parent app
BINDINGS = [Binding("n", "new_item", "New")]  # No priority

def _on_main_screen(self) -> bool:
    return len(self.screen_stack) == 1

def action_new_item(self):
    if not self._on_main_screen():
        return  # Don't fire when modal is open
    # ... action logic ...

# Modal
BINDINGS = [Binding("n", "something_else", "Other", priority=True)]
```

4. **DataTable Enter key:** Use event handlers instead of bindings since DataTable consumes Enter:

```python
@on(MyTable.RowSelected)
def on_row_selected(self, event):
    self.action_do_something()
```

---

*Last updated: Added Textual thread-safety patterns from Routines app SEGV investigation - 2026-01-07*
