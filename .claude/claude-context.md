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

**Status:** Multi-app suite with Todos, RSS Reader, and Routines apps
- Todo App: Full CRUD, search, filter, and sort
- RSS Reader: Feed management, item viewing, bookmarking
- Routines: Daily check-in tracking with executions and history

**Architecture:** Component-based with reactive state (Textual pattern)
- Models: Business logic and data classes
- Widgets: Self-contained UI components
- Apps: Main application classes with reactive state
- Database: Shared SQLite singleton

**Tech Stack:**
- Python 3.11+
- Textual (TUI framework)
- SQLite3 for persistence
- pytest for testing (221 tests, 100% pass rate)
- ruff for linting/formatting

## File References

- `README.md` - General project documentation and setup instructions
- `main.py` - Application entry point
- `organiser/` - Main Python package
  - `core/` - Shared infrastructure
    - `base_app.py` - BaseOrganiserApp with shared CSS theme
    - `database.py` - Database singleton
    - `mixins.py` - Shared mixins (VimNavigationMixin)
    - `widgets/` - Shared UI components (ConfirmDelete, etc.)
  - `apps/todos/` - Todo app implementation
  - `apps/rss/` - RSS Reader app implementation
  - `apps/routines/` - Routines app implementation
  - `launcher/` - App launcher/selector
- `tests/` - Test suite (215 tests)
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

### Modal Binding Conflicts (IMPORTANT)

Parent app bindings can interfere with modal bindings. This is critical for reusable modals.

**The Problem:**
- If parent app uses `priority=True`, those bindings are processed at the App level FIRST
- Even if the action returns early, the key event is consumed and never reaches the modal
- Result: Modal keyboard shortcuts don't work

**The Solution:**

1. **Parent app bindings:** Do NOT use `priority=True`
2. **Modal bindings:** USE `priority=True`
3. **Guard parent actions:** Check `_on_main_screen()` as defensive measure

```python
# Parent app - NO priority=True!
BINDINGS = [
    Binding("n", "new_item", "New"),      # No priority
    Binding("q", "quit", "Quit"),          # No priority
    Binding("j", "move_down", show=False), # Vim nav, no priority
]

def _on_main_screen(self) -> bool:
    """Check if we're on the main screen (no modals open)."""
    return len(self.screen_stack) == 1

def action_new_item(self):
    if not self._on_main_screen():
        return  # Defensive guard
    self.push_screen(...)

# Modal - USE priority=True
BINDINGS = [
    Binding("y", "confirm", "Yes", priority=True),
    Binding("n", "cancel", "No", priority=True),
    Binding("escape", "cancel", "Cancel", show=False, priority=True),
]
```

4. **DataTable Enter key:** Use event handlers instead of bindings since DataTable consumes Enter:

```python
@on(MyTable.RowSelected)
def on_row_selected(self, event):
    self.action_do_something()
```

5. **Don't bind Enter in confirmation modals:** It conflicts with button focus behavior. Use `y/n` keys instead.

### Shared Widgets

Reusable widgets live in `organiser/core/widgets/`:

**ConfirmDelete** - Confirmation dialog for delete operations:
```python
from organiser.core.widgets import ConfirmDelete

self.push_screen(
    ConfirmDelete(
        item_name="My Item",
        item_type="todo",           # Shows as "Delete Todo?"
        warning="Extra warning text" # Optional
    ),
    callback=self.handle_delete_confirmed
)

def handle_delete_confirmed(self, confirmed: bool) -> None:
    if confirmed:
        # Perform deletion
```

Keyboard shortcuts: `y` (confirm), `n`/`q`/`Escape` (cancel). Cancel button has default focus for safety.

### BaseOrganiserApp

All apps inherit from `BaseOrganiserApp` (`organiser/core/base_app.py`) which provides:
- Shared CSS theme (color palette, DataTable styling, status colors)
- Consistent look and feel across all apps

```python
from organiser.core.base_app import BaseOrganiserApp

class MyApp(BaseOrganiserApp):
    CSS_PATH = Path(__file__).parent / "styles.tcss"  # App-specific styles only
```

App-specific stylesheets should only contain styles unique to that app - the shared theme is automatically included.

### Shared Mixins

Reusable mixins live in `organiser/core/mixins.py`:

**VimNavigationMixin** - Vim-style table navigation (j/k/g/G):
```python
from organiser.core.mixins import VimNavigationMixin

class MyApp(App, VimNavigationMixin):
    BINDINGS = [
        # Your app bindings...
        *VimNavigationMixin.VIM_BINDINGS,  # Adds j/k/g/G
    ]

    def _get_navigation_table(self) -> DataTable | None:
        """Return the table to navigate, or None if unavailable."""
        try:
            return self.query_one(MyTable)
        except NoMatches:
            return None
```

For multi-table apps (like Routines), return the focused table:
```python
def _get_navigation_table(self) -> DataTable | None:
    focused = self.focused
    if isinstance(focused, DataTable):
        return focused
    return None
```

---

*Last updated: Added BaseOrganiserApp and consolidated CSS theme - 2026-01-07*
