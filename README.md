# Organiser

A personal productivity suite built with Python and Textual TUI framework.

## Intent

This is a 100% Vibe coded application. A am using it as a catalyst to test AI agent code generation abilities with a relatively simple application and feature set.
My goal is to determnine the strenghts and weakness' of these AI Agents and identify good workflows to take forward into other applications.

With the exception of this README section, the entire project is AI generated. I have not written the code, I do not review the code, I do not debug the code. Any feature work, debugging, and research is undertaken using LLM's and MCP gateways. I may offer guidance on technologies to choose, and at times suggest sweeping changes, but I do so without digging into the codebase.

## Purpose

This project is a multi-app productivity tool featuring a todo manager with comprehensive search, filter, and CRUD operations. Built to explore modern Python TUI development with Textual.

## Features

### Todo App

- **Full CRUD Operations**: Create, read, update, and delete todos with modal forms
- **Advanced Filtering**: Real-time search by ID, title, or description
- **Status Management**: Filter by pending, in progress, or completed
- **Multiple Sort Options**: Smart, newest, oldest, updated, or alphabetical
- **Keyboard Shortcuts**: Fast keyboard-driven workflow (n/e/d/c/q)
- **Reactive UI**: Live updates as you type and interact
- **Validation**: Input validation with clear error messages
- **Notifications**: Success and error toast notifications

## Project Structure

```
organiser/
├── organiser/                 # Main package
│   ├── core/                  # Shared infrastructure
│   │   └── database.py        # Singleton database manager
│   ├── apps/                  # Sub-applications
│   │   └── todos/             # Todo app
│   │       ├── app.py         # TodoApp main class
│   │       ├── database.py    # Todo-specific operations
│   │       ├── models.py      # Todo model & validation
│   │       ├── widgets/       # UI components
│   │       └── styles.tcss    # Todo app styles
│   └── styles/                # Global styles
├── tests/                     # Test suite (57 tests)
├── data/                      # SQLite database (gitignored)
├── main.py                    # Application entry point
└── pyproject.toml             # Python dependencies
```

## Requirements

- Python 3.11+ (managed via asdf)
- Dependencies managed via pyproject.toml

## Setup

```bash
# Install Python version
asdf install

# Create virtual environment
python -m venv .venv

# Activate virtual environment
source .venv/bin/activate  # On macOS/Linux
# or
.venv\Scripts\activate     # On Windows

# Install dependencies
pip install -e .
```

## Running

```bash
# Run the todo app
python main.py

# Or with virtual environment
.venv/bin/python main.py
```

## Testing

```bash
# Run all tests
pytest tests/ -v

# Or with virtual environment
.venv/bin/pytest tests/ -v

# Current test coverage: 57 tests, 100% pass rate
```

## Keyboard Shortcuts

- `n` - Create new todo
- `e` - Edit selected todo
- `d` - Delete selected todo (with confirmation)
- `c` - Clear all active filters
- `q` - Quit application
- `↑/↓` - Navigate todo list
- `Enter` - Select/activate

## Development

This project uses:

- **Textual**: Modern TUI framework with reactive components
- **SQLite**: Lightweight database with singleton pattern
- **pytest**: Comprehensive test suite
- **ruff**: Fast Python linter and formatter

## Architecture

- **MVC Pattern**: Clear separation of models, views (widgets), and controllers (app)
- **Reactive State**: Textual reactive properties for automatic UI updates
- **Async Workers**: Background threads for database operations
- **Modal Dialogs**: Context-preserving forms and confirmations
- **Component-based**: Reusable widgets (FilterBar, TodoTable, TodoForm)
