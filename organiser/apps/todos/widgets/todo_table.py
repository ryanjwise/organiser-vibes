"""TodoTable widget for displaying todos."""

from textual.widgets import DataTable

from organiser.apps.todos.models import Todo, format_status


class TodoTable(DataTable):
    """A table widget for displaying todos.

    This widget uses Textual's DataTable to display todos in a formatted table
    with columns for ID, Title, Status, Description, and Created date.
    """

    def on_mount(self) -> None:
        """Called when the widget is mounted."""
        # Add columns
        self.add_column("ID", key="id", width=6)
        self.add_column("Title", key="title", width=30)
        self.add_column("Status", key="status", width=15)
        self.add_column("Description", key="description", width=40)
        self.add_column("Created", key="created", width=20)

        # Enable cursor and zebra stripes
        self.cursor_type = "row"
        self.zebra_stripes = True

    def populate(self, todos: list[Todo]) -> None:
        """Populate the table with todos.

        Args:
            todos: List of Todo objects to display
        """
        # Clear existing rows
        self.clear()

        # Add todos to table
        for todo in todos:
            # Truncate long fields for display
            title = todo.title[:30] if len(todo.title) > 30 else todo.title
            description = (
                todo.description[:40] if todo.description and len(todo.description) > 40
                else todo.description or ""
            )

            # Format status with color classes
            status = self._format_status(todo.status)

            # Add row
            self.add_row(
                str(todo.id),
                title,
                status,
                description,
                todo.created_date,
                key=str(todo.id)
            )

    def _format_status(self, status: str) -> str:
        """Format status for display.

        Args:
            status: The status string

        Returns:
            str: Formatted status string
        """
        return format_status(status)
