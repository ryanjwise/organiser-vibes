"""Todo application - main app class."""

from pathlib import Path
from typing import Optional

from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Footer, Header

from organiser.apps.todos.database import TodoDatabase
from organiser.apps.todos.models import Todo
from organiser.apps.todos.widgets.filter_bar import FilterBar
from organiser.apps.todos.widgets.todo_form import TodoForm
from organiser.apps.todos.widgets.todo_table import TodoTable


class TodoApp(App):
    """Todo application.

    This is the main application class for the todo app. It can run standalone
    or be embedded in the main menu.
    """

    # CSS file for styling
    CSS_PATH = Path(__file__).parent / "styles.tcss"

    # Keyboard bindings
    BINDINGS = [
        Binding("n", "new_todo", "New", priority=True),
        Binding("e", "edit_todo", "Edit", priority=True),
        Binding("d", "delete_todo", "Delete", priority=True),
        Binding("c", "clear_filters", "Clear Filters", priority=True),
        Binding("q", "quit", "Quit", priority=True),
    ]

    def __init__(self, db_path: str = "data/organiser.db"):
        """Initialize the todo app.

        Args:
            db_path: Path to the SQLite database file
        """
        super().__init__()
        self.db_path = db_path
        self.db = TodoDatabase(db_path)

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

        # Watch for filter bar changes
        filter_bar = self.query_one(FilterBar)
        filter_bar.watch(filter_bar, "search_query", self._on_filter_changed)
        filter_bar.watch(filter_bar, "status_filter", self._on_filter_changed)
        filter_bar.watch(filter_bar, "sort_order", self._on_filter_changed)

        self.load_todos()

    def _on_filter_changed(self, value: str) -> None:
        """Handle filter bar changes.

        Args:
            value: The new value (unused, but required by watch signature)
        """
        self.load_todos()

    @work(thread=True)
    def load_todos(self) -> None:
        """Load todos from database in background thread.

        This method runs in a background thread to avoid blocking the UI
        while reading from the database. It uses the current filter settings.
        """
        # Get current filter settings from FilterBar
        filter_bar = self.query_one(FilterBar)

        # Query database with filters
        todos_data = self.db.query(
            search=filter_bar.search_query or None,
            status=filter_bar.status_filter if filter_bar.status_filter != "all" else None,
            sort=filter_bar.sort_order
        )

        todos = [Todo.from_dict(data) for data in todos_data]
        self.call_from_thread(self.display_todos, todos)

    def display_todos(self, todos: list[Todo]) -> None:
        """Update the UI with todos (runs in main thread).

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
        self.push_screen(TodoForm(title="Create New Todo"), self.handle_todo_created)

    def action_edit_todo(self) -> None:
        """Show the form to edit the selected todo."""
        table = self.query_one(TodoTable)

        # Get the currently selected row
        if table.cursor_row < 0 or table.row_count == 0:
            self.notify("No todo selected", severity="warning")
            return

        # Get the todo ID from the first column of the selected row
        row_key = table.get_row_at(table.cursor_row)
        todo_id = row_key[0]  # First column is ID

        # Load the todo data
        todo_data = self.db.get(todo_id)
        if not todo_data:
            self.notify("Todo not found", severity="error")
            return

        self.push_screen(
            TodoForm(title="Edit Todo", todo_data=todo_data),
            self.handle_todo_updated
        )

    def action_delete_todo(self) -> None:
        """Delete the selected todo with confirmation."""
        table = self.query_one(TodoTable)

        # Get the currently selected row
        if table.cursor_row < 0 or table.row_count == 0:
            self.notify("No todo selected", severity="warning")
            return

        # Get the todo ID from the first column of the selected row
        row_key = table.get_row_at(table.cursor_row)
        todo_id = row_key[0]  # First column is ID

        # Load the todo to show its title in confirmation
        todo_data = self.db.get(todo_id)
        if not todo_data:
            self.notify("Todo not found", severity="error")
            return

        # Confirm deletion
        def handle_confirm(confirmed: bool) -> None:
            if confirmed:
                self.delete_todo(todo_id)

        self.push_screen(
            self.create_confirmation_screen(todo_data["title"]),
            handle_confirm
        )

    def create_confirmation_screen(self, todo_title: str):
        """Create a confirmation dialog for deletion.

        Args:
            todo_title: Title of the todo being deleted

        Returns:
            A modal screen for confirmation
        """
        from textual.screen import ModalScreen
        from textual.containers import Container, Vertical
        from textual.widgets import Button, Label

        class ConfirmDelete(ModalScreen[bool]):
            """Confirmation dialog for deletion."""

            DEFAULT_CSS = """
            ConfirmDelete {
                align: center middle;
            }

            ConfirmDelete > Container {
                width: 50;
                height: auto;
                border: thick $error;
                background: $surface;
                padding: 1 2;
            }

            ConfirmDelete Label {
                width: 100%;
                text-align: center;
                margin-bottom: 1;
            }

            ConfirmDelete .title {
                color: $error;
                text-style: bold;
            }

            ConfirmDelete .buttons {
                height: auto;
                align: center middle;
                margin-top: 1;
            }

            ConfirmDelete Button {
                margin: 0 1;
            }
            """

            def __init__(self, title: str):
                super().__init__()
                self.todo_title = title

            def compose(self) -> ComposeResult:
                with Container():
                    yield Label("Delete Todo?", classes="title")
                    yield Label(f'"{self.todo_title}"')
                    yield Label("This action cannot be undone.")
                    with Vertical(classes="buttons"):
                        yield Button("Delete", variant="error", id="confirm_btn")
                        yield Button("Cancel", variant="default", id="cancel_btn")

            def on_button_pressed(self, event: Button.Pressed) -> None:
                if event.button.id == "confirm_btn":
                    self.dismiss(True)
                else:
                    self.dismiss(False)

        return ConfirmDelete(todo_title)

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

            # Reload todos and show success message
            self.call_from_thread(self.notify, "Todo created successfully", severity="information")
            self.load_todos()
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
                self.load_todos()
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
                self.load_todos()
            else:
                self.call_from_thread(self.notify, "Todo not found", severity="error")
        except Exception as e:
            self.call_from_thread(self.notify, f"Failed to delete todo: {e}", severity="error")

    def action_clear_filters(self) -> None:
        """Clear all active filters and reload todos."""
        filter_bar = self.query_one(FilterBar)
        filter_bar.clear_filters()
        self.notify("Filters cleared", severity="information")


if __name__ == "__main__":
    app = TodoApp()
    app.run()
