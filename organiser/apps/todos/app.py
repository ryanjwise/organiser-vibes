"""Todo application - main app class."""

from pathlib import Path

from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Footer, Header

from organiser.apps.todos.database import TodoDatabase
from organiser.apps.todos.models import Todo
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
        yield TodoTable(id="todo-table")
        yield Footer()

    def on_mount(self) -> None:
        """Called when the app is mounted."""
        self.title = "Organiser - Todos"
        self.sub_title = "Manage your tasks"
        self.load_todos()

    @work(thread=True)
    def load_todos(self) -> None:
        """Load todos from database in background thread.

        This method runs in a background thread to avoid blocking the UI
        while reading from the database.
        """
        todos_data = self.db.get_all()
        todos = [Todo.from_dict(data) for data in todos_data]
        self.call_from_thread(self.display_todos, todos)

    def display_todos(self, todos: list[Todo]) -> None:
        """Update the UI with todos (runs in main thread).

        Args:
            todos: List of Todo objects to display
        """
        table = self.query_one(TodoTable)
        table.populate(todos)


if __name__ == "__main__":
    app = TodoApp()
    app.run()
