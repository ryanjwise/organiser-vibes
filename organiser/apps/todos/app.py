"""Todo application - main app class."""

from pathlib import Path
from typing import Optional

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.css.query import NoMatches
from textual.message import Message
from textual.widgets import Footer, Header

from organiser.apps.todos.database import TodoDatabase
from organiser.apps.todos.models import Todo
from organiser.apps.todos.widgets.filter_bar import FilterBar
from organiser.core.widgets import ConfirmDelete
from organiser.apps.todos.widgets.todo_form import TodoForm
from organiser.apps.todos.widgets.todo_table import TodoTable


class TodoApp(App):
    """Todo application.

    This is the main application class for the todo app. It can run standalone
    or be embedded in the main menu.

    Thread Safety:
    -------------
    This app uses Textual's @work decorator for database operations to avoid
    blocking the UI. The threading pattern uses message passing for thread-safe
    DataTable updates:

    1. Main thread captures widget state and starts worker (load_todos)
    2. Worker thread performs database I/O (_load_todos_worker)
    3. Worker posts a message with data (post_message(TodosLoaded(...)))
    4. Message handler runs on main thread and updates UI (@on(TodosLoaded))

    IMPORTANT: Never manipulate DataTable from background threads - this causes
    SEGV crashes. Always use the message passing pattern for DataTable updates.
    """

    # Custom message for thread-safe data passing
    class TodosLoaded(Message):
        """Message sent when todos are loaded from database."""

        def __init__(self, todos: list["Todo"]) -> None:
            self.todos = todos
            super().__init__()

    # CSS file for styling
    CSS_PATH = Path(__file__).parent / "styles.tcss"

    # Keyboard bindings
    # Note: Do NOT use priority=True here - it prevents modal screens from capturing input
    BINDINGS = [
        Binding("n", "new_todo", "New"),
        Binding("e", "edit_todo", "Edit"),
        Binding("d", "delete_todo", "Delete"),
        Binding("s", "focus_search", "Search"),
        Binding("f", "cycle_status", "Filter Status"),
        Binding("c", "clear_filters", "Clear Filters"),
        Binding("q", "quit", "Quit"),
        # Vim navigation bindings
        Binding("j", "move_down", "Down", show=False),
        Binding("k", "move_up", "Up", show=False),
        Binding("g", "move_top", "Top", show=False),
        Binding("G", "move_bottom", "Bottom", show=False),
    ]

    def __init__(self, db_path: str = "data/organiser.db"):
        """Initialize the todo app.

        Args:
            db_path: Path to the SQLite database file
        """
        super().__init__()
        self.db_path = db_path
        self.db = TodoDatabase(db_path)
        self._load_worker = None  # Track current worker for cancellation

    def compose(self) -> ComposeResult:
        """Build the todo app UI.

        Yields:
            Widget: UI components
        """
        yield Header()
        yield FilterBar(id="filter-bar")
        yield TodoTable(id="todo-table")
        yield Footer()

    def on_mount(self) -> None:
        """Called when the app is mounted."""
        self.title = "Organiser - Todos"
        self.sub_title = "Manage your tasks"

        self.load_todos()

        # Set focus on the table so keyboard shortcuts work immediately
        table = self.query_one(TodoTable)
        table.focus()

    def _on_main_screen(self) -> bool:
        """Check if we're on the main screen (no modals open)."""
        return len(self.screen_stack) == 1

    def on_filter_bar_changed(self, message: FilterBar.Changed) -> None:
        """Handle filter bar changes.

        Args:
            message: FilterBar.Changed message
        """
        self.load_todos()

    def load_todos(self) -> None:
        """Load todos from database in background thread.

        This method captures filter values in the main thread, then delegates
        to a worker thread to avoid blocking the UI while reading from the database.

        Uses worker cancellation to prevent race conditions from overlapping loads.
        """
        # Cancel any existing worker to prevent race conditions
        if self._load_worker is not None and self._load_worker.is_running:
            self._load_worker.cancel()

        # Capture filter values in main thread (safe to access widgets here)
        filter_bar = self.query_one(FilterBar)
        search = filter_bar.filter_search_query or None
        status = filter_bar.filter_status if filter_bar.filter_status != "all" else None
        sort = filter_bar.filter_sort_order

        # Delegate to worker thread with captured values
        self._load_worker = self._load_todos_worker(search, status, sort)

    @work(thread=True)
    def _load_todos_worker(self, search: Optional[str], status: Optional[str], sort: str) -> None:
        """Worker method that runs in background thread.

        Uses message passing for thread-safe DataTable updates.

        Args:
            search: Search query string
            status: Status filter
            sort: Sort order
        """
        try:
            # Query database with filters (no widget access - thread safe)
            todos_data = self.db.query(search=search, status=status, sort=sort)
            todos = [Todo.from_dict(data) for data in todos_data]
            # Post message instead of calling UI methods directly
            self.post_message(self.TodosLoaded(todos))
        except Exception as e:
            # Notify user of database errors (notify is safe via call_from_thread)
            self.call_from_thread(
                self.notify,
                f"Failed to load todos: {e}",
                severity="error"
            )
            # Post empty list to clear potentially stale data
            self.post_message(self.TodosLoaded([]))

    @on(TodosLoaded)
    def _handle_todos_loaded(self, event: TodosLoaded) -> None:
        """Handle loaded todos data on the main thread.

        This ensures all DataTable updates happen on the main thread,
        preventing SEGV crashes from thread-unsafe operations.
        """
        self.display_todos(event.todos)

    def display_todos(self, todos: list[Todo]) -> None:
        """Update the UI with todos (runs on main thread only).

        Args:
            todos: List of Todo objects to display
        """
        table = self.query_one(TodoTable)
        table.populate(todos)

        # Update subtitle with active filters
        filter_bar = self.query_one(FilterBar)
        filters_summary = filter_bar.get_active_filters_summary()
        self.sub_title = f"Manage your tasks | {filters_summary}"

    def action_new_todo(self) -> None:
        """Show the form to create a new todo."""
        if not self._on_main_screen():
            return
        self.push_screen(TodoForm(title="Create New Todo"), self.handle_todo_created)

    def action_edit_todo(self) -> None:
        """Show the form to edit the selected todo."""
        if not self._on_main_screen():
            return
        table = self.query_one(TodoTable)

        # Get the currently selected row
        if table.cursor_row < 0 or table.row_count == 0:
            self.notify("No todo selected", severity="warning")
            return

        # Get the todo ID from the first column of the selected row
        row_key = table.get_row_at(table.cursor_row)
        todo_id = row_key[0]  # First column is ID

        # Load the todo data
        todo_data = self.db.find(todo_id)
        if not todo_data:
            self.notify("Todo not found", severity="error")
            return

        self.push_screen(
            TodoForm(title="Edit Todo", todo_data=todo_data),
            self.handle_todo_updated
        )

    def action_delete_todo(self) -> None:
        """Delete the selected todo with confirmation."""
        if not self._on_main_screen():
            return
        table = self.query_one(TodoTable)

        # Get the currently selected row
        if table.cursor_row < 0 or table.row_count == 0:
            self.notify("No todo selected", severity="warning")
            return

        # Get the todo ID from the first column of the selected row
        row_key = table.get_row_at(table.cursor_row)
        todo_id = row_key[0]  # First column is ID

        # Load the todo to show its title in confirmation
        todo_data = self.db.find(todo_id)
        if not todo_data:
            self.notify("Todo not found", severity="error")
            return

        # Confirm deletion
        def handle_confirm(confirmed: bool) -> None:
            if confirmed:
                self.delete_todo(todo_id)

        self.push_screen(
            ConfirmDelete(item_name=todo_data["title"], item_type="todo"),
            handle_confirm
        )

    @work(thread=True)
    def handle_todo_created(self, result: Optional[dict]) -> None:
        """Handle new todo creation result.

        Args:
            result: Form result dict or None if cancelled
        """
        if result is None:
            return

        try:
            # Create the todo in the database
            todo_id = self.db.create(
                title=result["title"],
                description=result["description"],
                status=result["status"]
            )

            # Reload todos and show success message (using call_from_thread for thread safety)
            self.call_from_thread(self.notify, "Todo created successfully", severity="information")
            self.call_from_thread(self.load_todos)
        except Exception as e:
            self.call_from_thread(self.notify, f"Failed to create todo: {e}", severity="error")

    @work(thread=True)
    def handle_todo_updated(self, result: Optional[dict]) -> None:
        """Handle todo update result.

        Args:
            result: Form result dict or None if cancelled
        """
        if result is None:
            return

        try:
            # Update the todo in the database
            success = self.db.update(
                todo_id=result["id"],
                title=result["title"],
                description=result["description"],
                status=result["status"]
            )

            if success:
                self.call_from_thread(self.notify, "Todo updated successfully", severity="information")
                self.call_from_thread(self.load_todos)
            else:
                self.call_from_thread(self.notify, "Todo not found", severity="error")
        except Exception as e:
            self.call_from_thread(self.notify, f"Failed to update todo: {e}", severity="error")

    @work(thread=True)
    def delete_todo(self, todo_id: int) -> None:
        """Delete a todo from the database.

        Args:
            todo_id: ID of the todo to delete
        """
        try:
            success = self.db.destroy(todo_id)

            if success:
                self.call_from_thread(self.notify, "Todo deleted successfully", severity="information")
                self.call_from_thread(self.load_todos)
            else:
                self.call_from_thread(self.notify, "Todo not found", severity="error")
        except Exception as e:
            self.call_from_thread(self.notify, f"Failed to delete todo: {e}", severity="error")

    def action_focus_search(self) -> None:
        """Focus on the search input box."""
        if not self._on_main_screen():
            return
        filter_bar = self.query_one(FilterBar)
        filter_bar.focus_search()

    def action_cycle_status(self) -> None:
        """Cycle through status filter options."""
        if not self._on_main_screen():
            return
        filter_bar = self.query_one(FilterBar)
        filter_bar.cycle_status()

    def action_clear_filters(self) -> None:
        """Clear all active filters and reload todos."""
        if not self._on_main_screen():
            return
        filter_bar = self.query_one(FilterBar)
        filter_bar.clear_filters()
        self.notify("Filters cleared", severity="information")

    def return_focus_to_table(self) -> None:
        """Return focus to the todo table.

        Called by FilterBar when user presses Enter in search box.
        """
        table = self.query_one(TodoTable)
        table.focus()

    def action_move_down(self) -> None:
        """Move cursor down in the table (vim j key)."""
        try:
            table = self.query_one(TodoTable)
            if table.row_count > 0:
                table.action_cursor_down()
        except NoMatches:
            # Table widget not mounted yet
            pass
        except AttributeError as e:
            # Log unexpected errors for debugging
            self.log.warning(f"Table navigation failed: {e}")

    def action_move_up(self) -> None:
        """Move cursor up in the table (vim k key)."""
        try:
            table = self.query_one(TodoTable)
            if table.row_count > 0:
                table.action_cursor_up()
        except NoMatches:
            # Table widget not mounted yet
            pass
        except AttributeError as e:
            # Log unexpected errors for debugging
            self.log.warning(f"Table navigation failed: {e}")

    def action_move_top(self) -> None:
        """Move cursor to top of table (vim g key)."""
        try:
            table = self.query_one(TodoTable)
            if table.row_count > 0:
                table.move_cursor(row=0)
        except NoMatches:
            # Table widget not mounted yet
            pass
        except AttributeError as e:
            # Log unexpected errors for debugging
            self.log.warning(f"Table navigation failed: {e}")

    def action_move_bottom(self) -> None:
        """Move cursor to bottom of table (vim G key)."""
        try:
            table = self.query_one(TodoTable)
            if table.row_count > 0:
                table.move_cursor(row=table.row_count - 1)
        except NoMatches:
            # Table widget not mounted yet
            pass
        except AttributeError as e:
            # Log unexpected errors for debugging
            self.log.warning(f"Table navigation failed: {e}")


if __name__ == "__main__":
    app = TodoApp()
    app.run()
