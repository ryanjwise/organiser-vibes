# Organiser Migration Plan: Ruby/TTY → Python/Textual

**Status:** Phase 1 Complete - Foundation Working
**Date Started:** 2025-11-28
**Phase 1 Completed:** 2025-11-28
**Approach:** Full rewrite with clean slate architecture
**Priorities:** Better UX + Feature Parity

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Architectural Decisions](#architectural-decisions)
3. [Directory Structure](#directory-structure)
4. [Database Strategy](#database-strategy)
5. [Key Design Patterns](#key-design-patterns)
6. [Migration Phases](#migration-phases)
7. [Feature Mapping](#feature-mapping)
8. [Testing Strategy](#testing-strategy)
9. [Development Workflow](#development-workflow)
10. [Future Expansion](#future-expansion)

---

## Executive Summary

### Why Python/Textual?

Migrating from Ruby/TTY to Python/Textual for:
- **Modern async/reactive UI** - Reactive attributes and CSS-like styling
- **Better widget library** - Built-in DataTable, modals, rich components
- **Hot reload & dev tools** - CSS hot reload, textual console for debugging
- **Python ecosystem** - Access to extensive Python libraries

### What We're Building

A multi-app personal productivity suite starting with a todo app, designed to expand to planner, notes, reminders, and more.

### Current State (Ruby/TTY)

**Achievements:**
- Fully functional MVC todo app with 84 passing tests (100% pass rate)
- Complete CRUD operations with search, filter, sort
- SQLite persistence with migration support
- 1,200+ lines of production code, 830+ lines of tests
- Professional architecture with comprehensive test coverage

**What We're Keeping:**
- Database schema and business logic
- Search/filter/sort functionality
- Status workflow (pending → in_progress → completed)
- TDD approach with comprehensive testing
- Seed data functionality

**What We're Improving:**
- Component-based architecture (vs MVC)
- Reactive state management (vs imperative)
- Always-visible filters (vs menu-driven)
- Modal forms (vs full-screen prompts)
- Live UI updates (vs screen redraws)
- CSS theming (vs hardcoded colors)

---

## Architectural Decisions

### 1. Multi-App Architecture

**Decision:** Design for multiple sub-apps from the start (todos, planner, notes, reminders)

**Rationale:**
- Avoid large file migrations later
- Clean separation between apps
- Shared infrastructure for common patterns
- Each app can run standalone or integrated

### 2. Database Strategy

**Decision:** Single shared SQLite database (`data/organiser.db`) with separate tables per app

**Rationale:**
- Simple backup/restore (one file)
- Flexibility for cross-app features later
- Clean separation at table level
- Each app manages its own schema
- Can export/import individual apps if needed

**Alternatives Considered:**
- Separate DB per app: Harder to backup, no cross-app queries
- Shared DB with relations: Can add later when needed

### 3. Navigation Pattern

**Decision:** Full-screen app switching (for now)

**Rationale:**
- Simplest implementation
- Clean mental model (one app at a time)
- Easy to change later to tabs or split-screen
- Matches typical TUI patterns

**Future Options:**
- Push/pop screen navigation with back button
- Tab-based switching (browser-like)
- Split-screen for multiple apps

### 4. Data Location

**Decision:** Keep data in project directory (`data/organiser.db`) during development

**Rationale:**
- Simple for development/testing
- Easy to reset and iterate
- Can move to XDG standard location later (`~/.local/share/organiser/`)

### 5. Architecture Pattern

**Decision:** Component-based with reactive state (Textual way) vs traditional MVC

**Comparison:**

| Aspect | Ruby/TTY (MVC) | Python/Textual (Component) |
|--------|----------------|----------------------------|
| Structure | Model/View/Controller split | Self-contained widgets + App |
| State | Manual tracking in controller | Reactive attributes (auto-update) |
| Updates | Imperative (call view methods) | Declarative (watch/compute) |
| Events | Controller handles all | Widgets handle own events |
| Code | Separate files per layer | Co-located by feature |

**Example Comparison:**

```ruby
# Ruby MVC - Controller mediates
class TodoController
  def update_filter(status)
    @filter_status = status
    todos = Todo.query(status: status)
    @view.show_todos(todos)
  end
end
```

```python
# Textual - Reactive updates
class TodoApp(App):
    filter_status = reactive("all")

    def watch_filter_status(self, old, new):
        # Automatically called when filter_status changes
        self.refresh_todos()
```

---

## Directory Structure

### Final Structure

```
organiser/
├── organiser/                     # Main package
│   ├── __init__.py
│   ├── main_app.py                # Root app with main menu (future)
│   │
│   ├── core/                      # Shared infrastructure
│   │   ├── __init__.py
│   │   ├── database.py            # Shared database singleton
│   │   ├── base_widgets.py        # Shared widget components
│   │   └── utils.py               # Common utilities
│   │
│   ├── apps/                      # Sub-applications
│   │   ├── __init__.py
│   │   │
│   │   ├── todos/                 # Todo app
│   │   │   ├── __init__.py
│   │   │   ├── app.py             # TodoApp class
│   │   │   ├── database.py        # Todo-specific DB operations
│   │   │   ├── models.py          # Todo model/business logic
│   │   │   ├── widgets/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── todo_table.py  # DataTable for todos
│   │   │   │   ├── todo_form.py   # Create/edit modal
│   │   │   │   └── filter_bar.py  # Search/filter controls
│   │   │   └── styles.tcss        # Todo app styles
│   │   │
│   │   ├── planner/               # Future: Planner app
│   │   │   └── ...
│   │   ├── notes/                 # Future: Notes app
│   │   │   └── ...
│   │   └── reminders/             # Future: Reminders app
│   │       └── ...
│   │
│   └── styles/                    # Global styles
│       ├── theme.tcss             # Shared theme variables
│       └── common.tcss            # Common component styles
│
├── data/                          # Data directory (gitignored)
│   └── organiser.db               # Single shared database
│
├── tests/                         # Test suite
│   ├── __init__.py
│   ├── core/
│   │   ├── test_database.py
│   │   └── test_utils.py
│   ├── apps/
│   │   └── todos/
│   │       ├── test_database.py
│   │       ├── test_models.py
│   │       ├── test_widgets.py
│   │       └── test_app.py
│   └── conftest.py                # Shared test fixtures
│
├── docs/                          # Documentation
│   └── architecture.md            # Architecture decisions
│
├── main.py                        # Entry point
├── pyproject.toml                 # Dependencies & config
├── .python-version                # Python version (3.11+)
├── .gitignore
├── README.md
└── MIGRATION_PLAN.md              # This file
```

### Key Principles

1. **Feature-based organization**: Code organized by app, not by layer
2. **Clear boundaries**: Each app is self-contained
3. **Shared infrastructure**: Common patterns in `core/`
4. **Consistent structure**: Each app follows same pattern
5. **Test mirroring**: Test structure mirrors source structure

---

## Database Strategy

### Schema Management

Each app manages its own tables using `CREATE TABLE IF NOT EXISTS`:

```python
# organiser/apps/todos/database.py
class TodoDatabase:
    def _create_schema(self):
        """Create todos table if not exists."""
        with self.db.transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS todos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    status TEXT DEFAULT 'pending',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    completed_at DATETIME DEFAULT NULL
                )
            """)
```

### Database Singleton Pattern

```python
# organiser/core/database.py
class Database:
    """Shared database manager for all apps."""

    _instance = None  # Singleton - one connection shared

    def __new__(cls, db_path="data/organiser.db"):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
```

**Benefits:**
- Single connection shared across all apps
- Thread-safe with proper locking
- Easy to mock for testing
- Consistent transaction management

### Async Database Operations

Textual is fully async, SQLite is blocking. Use **workers** pattern:

```python
from textual import work

class TodoApp(App):
    @work(thread=True)
    def load_todos(self):
        """Run blocking DB operations in background thread."""
        todos = self.db.get_all()  # Blocking call

        # Update UI from main thread
        self.call_from_thread(self.display_todos, todos)

    def display_todos(self, todos):
        """Update UI (runs in main thread)."""
        table = self.query_one(TodoTable)
        table.populate(todos)
```

**Key Points:**
- Use `@work(thread=True)` for blocking I/O
- Use `call_from_thread()` to update UI
- Use `exclusive=True` to cancel previous workers
- Never access widgets directly from worker threads

### Future: Cross-App Features

When we need to link data across apps:

```sql
-- Example: Link todos to planner events
CREATE TABLE todo_event_links (
    todo_id INTEGER REFERENCES todos(id),
    event_id INTEGER REFERENCES planner_events(id),
    PRIMARY KEY (todo_id, event_id)
);
```

---

## Key Design Patterns

### 1. Sub-App Interface

Each app follows a consistent interface:

```python
# organiser/apps/todos/app.py
class TodoApp(App):
    """Todo application - can run standalone or embedded."""

    CSS_PATH = "styles.tcss"

    def __init__(self, db_path=None):
        super().__init__()
        self.db_path = db_path or "data/organiser.db"

    def compose(self):
        """Build the todo app UI."""
        yield Header()
        yield TodoTable()
        yield Footer()
```

**Requirements for each app:**
- Can run standalone (`TodoApp().run()`)
- Can be embedded in main menu
- Accepts optional db_path for testing
- Self-contained (no dependencies on other apps)

### 2. Reactive State Management

Replace controller logic with reactive attributes:

```python
class TodoApp(App):
    # Reactive state
    search_query = reactive("")
    filter_status = reactive("all")
    sort_by = reactive("smart")

    def watch_search_query(self, old, new):
        """Auto-refresh when search changes."""
        self.refresh_todos()

    def watch_filter_status(self, old, new):
        """Auto-refresh when filter changes."""
        self.refresh_todos()

    @work(thread=True)
    def refresh_todos(self):
        """Load filtered todos in background."""
        todos = self.db.query(
            search=self.search_query,
            status=self.filter_status,
            sort=self.sort_by
        )
        self.call_from_thread(self.display_todos, todos)
```

**Benefits:**
- Automatic UI updates
- Declarative (what, not how)
- Easy to debug (watch methods log changes)
- Less boilerplate than controllers

### 3. Shared Widgets

Common widgets in `core/base_widgets.py`:

```python
from textual.widgets import Static
from textual.reactive import reactive

class StatusIndicator(Static):
    """Reusable status indicator widget."""

    status = reactive("pending")

    def render(self):
        colors = {
            "pending": "white",
            "in_progress": "yellow",
            "completed": "green"
        }
        return f"[{colors.get(self.status, 'white')}]{self.status}[/]"
```

Apps can use or extend shared widgets.

### 4. CSS Theming

Global theme with app-specific overrides:

```css
/* organiser/styles/theme.tcss */
Screen {
    background: $surface;
}

.status-pending { color: $warning; }
.status-in-progress { color: $accent; }
.status-completed { color: $success; }
```

```css
/* organiser/apps/todos/styles.tcss */
@import "../../styles/theme.tcss";

TodoTable {
    border: solid $primary;
}
```

---

## Migration Phases

### Phase 1: Foundation ✅ COMPLETED

**Goal:** Working todo app with core features

**Tasks:**
- [x] Design multi-app directory structure
- [x] Create project structure (directories, __init__.py files)
- [x] Setup pyproject.toml with dependencies
- [x] Implement shared database singleton
- [x] Create todo database operations
- [x] Build todo model with business logic
- [x] Implement basic TodoApp class
- [x] Create TodoTable widget (display only)
- [x] Add basic CSS styling
- [x] Working entry point (main.py)

**Deliverable:** ✅ App launches, shows empty todo list

### Phase 2: Core CRUD

**Goal:** Create, read, update, delete todos

**Tasks:**
- [ ] Implement TodoForm modal widget
- [ ] Add create todo functionality
- [ ] Add update todo functionality
- [ ] Add delete todo with confirmation
- [ ] Add keyboard shortcuts (n/e/d/q)
- [ ] Error handling and validation
- [ ] Success/error messages

**Deliverable:** Full CRUD operations working

### Phase 3: Advanced Features

**Goal:** Feature parity with Ruby version

**Tasks:**
- [ ] Implement FilterBar widget
- [ ] Add search functionality (by ID, title, description)
- [ ] Add status filtering (pending/in_progress/completed/all)
- [ ] Add sorting (smart/newest/oldest/updated/alpha)
- [ ] Live filter updates (reactive)
- [ ] Display active filters
- [ ] Clear filters functionality

**Deliverable:** All Ruby features ported

### Phase 4: UX Enhancements

**Goal:** Better UX than Ruby version

**Tasks:**
- [ ] Add stats panel (count by status)
- [ ] Improve visual design with CSS
- [ ] Add help overlay (? key)
- [ ] Column sorting in DataTable
- [ ] Real-time search (as you type)
- [ ] Visual filter indicators
- [ ] Smooth transitions/animations

**Deliverable:** Superior UX to original

### Phase 5: Testing & Polish

**Goal:** Production-ready quality

**Tasks:**
- [ ] Write database tests
- [ ] Write model tests
- [ ] Write widget tests
- [ ] Write integration tests with Pilot
- [ ] Add snapshot tests for UI
- [ ] Achieve 80%+ test coverage
- [ ] Add seed data command
- [ ] Update documentation

**Deliverable:** 80%+ test coverage, comprehensive docs

### Phase 6: Main Menu (Future)

**Goal:** Support multiple apps

**Tasks:**
- [ ] Implement MainApp with menu
- [ ] Add app switching logic
- [ ] Update main.py to launch MainApp
- [ ] Add CLI arguments for direct app launch
- [ ] Add navigation between apps

**Deliverable:** Choose which app to launch

### Phase 7: Second App (Future)

**Goal:** Validate multi-app architecture

**Tasks:**
- [ ] Choose second app (planner/notes/reminders)
- [ ] Implement second app following todos pattern
- [ ] Add second app's table to shared database
- [ ] Enable in main menu
- [ ] Test cross-app workflows

**Deliverable:** Two working apps, proven architecture

---

## Feature Mapping

### Core Features

| Ruby/TTY Feature | Textual Implementation | Status |
|------------------|------------------------|--------|
| **Data Model** |
| Todo.create | TodoDatabase.create() | Pending |
| Todo.all | TodoDatabase.get_all() | Pending |
| Todo.find(id) | TodoDatabase.find(id) | Pending |
| Todo.query() | TodoDatabase.query() | Pending |
| Todo.destroy(id) | TodoDatabase.destroy(id) | Pending |
| Todo.seed(count) | CLI: --seed count | Pending |
| **CRUD Operations** |
| Create todo | TodoForm modal | Pending |
| View todos | TodoTable widget | Pending |
| Update todo | TodoForm modal (edit mode) | Pending |
| Delete todo | Delete with confirmation | Pending |
| **Search & Filter** |
| Search by ID | FilterBar with search input | Pending |
| Search by text | Live search as you type | Pending |
| Filter by status | Status dropdown | Pending |
| Sort options | Sort dropdown | Pending |
| Clear filters | Clear button | Pending |
| **UI/UX** |
| Status colors | CSS classes | Pending |
| Pagination | DataTable scrolling | Pending |
| Keyboard shortcuts | App.BINDINGS | Pending |
| Menus | Modal dialogs | Pending |
| Error messages | Toast notifications | Pending |

### Enhancements Over Ruby Version

| Feature | Ruby/TTY | Textual | Benefit |
|---------|----------|---------|---------|
| **Filters** | Menu-driven | Always visible | Faster workflow |
| **Search** | Submit to search | Live as you type | Instant feedback |
| **Forms** | Full-screen prompts | Modal overlays | Better context |
| **Tables** | Manual formatting | DataTable widget | Sorting, scrolling |
| **Updates** | Full screen redraw | Reactive updates | Smoother UX |
| **Styling** | Hardcoded colors | CSS with hot reload | Easy theming |
| **Stats** | Not present | Live stats panel | Better overview |
| **Help** | Not present | Help overlay (?) | Discoverability |

---

## Testing Strategy

### Test Coverage Goals

- **Database:** 100% - Pure Python, easy to test
- **Models:** 100% - Business logic unit tests
- **Widgets:** 80% - Visual snapshots + behavior
- **App:** 70% - Key user flows

### Test Types

#### 1. Unit Tests (Database & Models)

```python
# tests/apps/todos/test_database.py
def test_create_todo(todo_db):
    """Test creating a todo."""
    todo_id = todo_db.create("Test todo", "Description")
    assert todo_id is not None

    todos = todo_db.get_all()
    assert len(todos) == 1
    assert todos[0]["title"] == "Test todo"
```

#### 2. Widget Tests

```python
# tests/apps/todos/test_widgets.py
async def test_todo_table_displays_todos():
    """Test TodoTable widget."""
    app = App()
    async with app.run_test():
        table = TodoTable()
        await app.mount(table)

        todos = [Todo(1, "Test", "pending")]
        table.populate(todos)

        assert table.row_count == 1
```

#### 3. Snapshot Tests (Visual Regression)

```python
# tests/apps/todos/test_app.py
async def test_initial_screen(snap_compare):
    """Test visual appearance."""
    app = TodoApp()
    async with app.run_test() as pilot:
        assert await snap_compare(app)
```

#### 4. Integration Tests (User Flows)

```python
# tests/apps/todos/test_app.py
async def test_create_todo_flow():
    """Test complete create workflow."""
    app = TodoApp()
    async with app.run_test() as pilot:
        # Press 'n' to create
        await pilot.press("n")

        # Fill form
        await pilot.click("#title")
        await pilot.press(*"Buy milk")

        # Submit
        await pilot.press("enter")

        # Verify todo appears
        table = app.query_one(TodoTable)
        assert table.row_count == 1
```

### Test Fixtures

```python
# tests/conftest.py
import pytest
from pathlib import Path
import tempfile

@pytest.fixture
def temp_db():
    """Temporary database for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        yield db_path

@pytest.fixture
def todo_db(temp_db):
    """Todo database instance."""
    from organiser.apps.todos.database import TodoDatabase
    db = TodoDatabase(temp_db)
    yield db
    db.db.close()

@pytest.fixture
def sample_todos(todo_db):
    """Create sample todos."""
    todo_db.create("Todo 1", "Description 1", "pending")
    todo_db.create("Todo 2", "Description 2", "in_progress")
    todo_db.create("Todo 3", "Description 3", "completed")
    return todo_db
```

---

## Development Workflow

### Setup

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # or `.venv\Scripts\activate` on Windows

# Install in development mode
pip install -e ".[dev]"

# Verify installation
python main.py
```

### Daily Development

**Terminal 1: Dev Console**
```bash
textual console
```

**Terminal 2: Run App with Hot Reload**
```bash
textual run --dev main.py
```

**Terminal 3: Run Tests**
```bash
# Watch mode
pytest --watch

# Or manual
pytest
pytest -v  # Verbose
pytest tests/apps/todos/  # Specific directory
pytest -k "test_create"  # Specific test pattern
```

### Iteration Cycle

1. **Make code changes** (Python or CSS)
2. **CSS changes**: See instantly (hot reload)
3. **Python changes**: Restart app (auto with pytest-watch)
4. **Check console**: See logs and debug output
5. **Run tests**: `pytest` for quick feedback
6. **Commit**: When tests pass

### Key Commands

```bash
# Run app
python main.py

# Run app with dev tools
textual run --dev main.py

# Dev console (in separate terminal)
textual console

# Run tests
pytest
pytest --snapshot-update  # Update snapshots
pytest --cov  # With coverage

# Linting
ruff check .
ruff format .

# Type checking
mypy organiser/
```

---

## Future Expansion

### Adding a New App (Example: Planner)

**Step 1: Create Structure**
```bash
mkdir -p organiser/apps/planner/widgets
touch organiser/apps/planner/{__init__.py,app.py,database.py,models.py}
touch organiser/apps/planner/widgets/__init__.py
touch organiser/apps/planner/styles.tcss
```

**Step 2: Implement Database**
```python
# organiser/apps/planner/database.py
from organiser.core.database import Database

class PlannerDatabase:
    def __init__(self, db_path="data/organiser.db"):
        self.db = Database(db_path)
        self._create_schema()

    def _create_schema(self):
        with self.db.transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS planner_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    start_time DATETIME NOT NULL,
                    end_time DATETIME,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
```

**Step 3: Implement App**
```python
# organiser/apps/planner/app.py
class PlannerApp(App):
    def __init__(self, db_path=None):
        super().__init__()
        self.db = PlannerDatabase(db_path)
```

**Step 4: Add to Main Menu**
```python
# organiser/main_app.py
def on_button_pressed(self, event):
    if event.button.id == "planner":
        from organiser.apps.planner.app import PlannerApp
        self.switch_screen(PlannerApp())
```

**Step 5: Enable Button**
```python
# Update MainApp.compose()
yield Button("📅 Planner", id="planner")  # Remove disabled=True
```

### Potential Future Apps

1. **Planner/Calendar**
   - Day/week/month views
   - Event scheduling
   - Recurring events
   - Link to todos

2. **Notes**
   - Markdown support
   - Tagging system
   - Full-text search
   - Linked notes

3. **Reminders**
   - Time-based alerts
   - Location-based (future)
   - Recurring reminders
   - Snooze functionality

4. **Habits**
   - Daily habit tracking
   - Streak tracking
   - Habit statistics
   - Visual progress

5. **Journal**
   - Daily entries
   - Mood tracking
   - Searchable history
   - Markdown support

---

## Dependencies

### Core Dependencies

```toml
[project]
dependencies = [
    "textual>=0.90.0",  # TUI framework
]
```

### Development Dependencies

```toml
[project.optional-dependencies]
dev = [
    "textual-dev>=1.6.0",           # Dev tools (console, hot reload)
    "pytest>=8.0.0",                # Testing framework
    "pytest-asyncio>=0.24.0",       # Async test support
    "pytest-textual-snapshot>=1.0.0", # Visual regression testing
    "ruff>=0.6.0",                  # Fast linter/formatter
]
```

### Notable Exclusions

- **No ORM**: Using raw SQLite (simpler, sufficient for TUI use case)
- **No aiosqlite**: Using workers pattern for async (more explicit control)
- **No faker**: Will use Python's `random` + lists for seed data
- **No mypy (optional)**: Can add later if desired

---

## Success Criteria

### Phase 1 Complete When: ✅ DONE
- [x] App launches without errors
- [x] Shows empty todo list with proper UI
- [x] Can exit with 'q' key
- [x] Database file created and initialized
- [ ] Basic tests pass (deferred to Phase 5)

### Phase 2 Complete When:
- [ ] Can create new todos
- [ ] Can view todo list
- [ ] Can update existing todos
- [ ] Can delete todos
- [ ] All CRUD operations have tests

### Phase 3 Complete When:
- [ ] Search works (by ID, title, description)
- [ ] Filtering works (by status)
- [ ] Sorting works (all 5 modes)
- [ ] Filters update reactively
- [ ] Feature parity with Ruby version achieved

### Phase 4 Complete When:
- [ ] Stats panel shows live counts
- [ ] Visual design polished with CSS
- [ ] Help overlay implemented
- [ ] UX feels better than Ruby version

### Phase 5 Complete When:
- [ ] 80%+ test coverage achieved
- [ ] All critical paths have tests
- [ ] Snapshot tests prevent regressions
- [ ] Documentation updated

### Full Migration Complete When:
- [ ] All Ruby features ported
- [ ] Better UX than original
- [ ] Comprehensive test suite
- [ ] Production-ready code quality
- [ ] Ready for second app addition

---

## Risk Mitigation

### Potential Risks

1. **Textual Learning Curve**
   - Mitigation: Start simple, iterate, reference examples
   - Resources: Official docs, Real Python tutorial, Posting source

2. **Async/Workers Complexity**
   - Mitigation: Follow established patterns, test thoroughly
   - Pattern: `@work(thread=True)` + `call_from_thread()`

3. **Testing Challenges**
   - Mitigation: Use pytest-textual-snapshot, test-driven approach
   - Start with unit tests, add integration tests gradually

4. **Feature Creep**
   - Mitigation: Follow phases strictly, don't add "nice-to-haves" early
   - Focus: Phase 1 → Phase 2 → Phase 3 (feature parity first)

5. **Architecture Changes**
   - Mitigation: Design documented, clear phases, incremental approach
   - Review: Can always refactor later with working tests

---

## References

### Documentation
- Textual Guide: https://textual.textualize.io/guide/
- Textual Widget Gallery: https://textual.textualize.io/widget_gallery/
- Workers Guide: https://textual.textualize.io/guide/workers/
- Testing Guide: https://textual.textualize.io/guide/testing/
- Reactivity Guide: https://textual.textualize.io/guide/reactivity/

### Tutorials & Examples
- Real Python Contact Book: https://realpython.com/contact-book-python-textual/
- Posting (Open Source TUI): https://github.com/darrenburns/posting
- Textual Examples: https://textual.textualize.io/examples/

### Research Conducted
- Database best practices for Textual apps
- Architecture patterns (MVC vs component-based)
- Async database handling strategies
- Testing approaches for TUIs
- Hot reload capabilities and limitations

---

## Revision History

| Date | Version | Changes | Author |
|------|---------|---------|--------|
| 2025-11-28 | 1.0 | Initial plan created | Planning session |
| 2025-11-28 | 1.1 | Phase 1 completed - Foundation working | Implementation session |

---

## Notes

- This is a living document - update as decisions change
- Mark phases complete as we progress
- Add learnings and gotchas as discovered
- Keep as single source of truth for architecture

---

**Next Action:** Implement Phase 2 (Core CRUD) - Add create, update, delete functionality with TodoForm modal
