"""Task editor modal for managing tasks within a routine."""

from typing import Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Label

from organiser.apps.routines.widgets.confirm_delete import ConfirmDelete
from organiser.apps.routines.widgets.task_form import TaskForm


class TaskEditor(ModalScreen[None]):
    """Modal screen for managing tasks within a routine."""

    DEFAULT_CSS = """
    TaskEditor {
        align: center middle;
    }

    TaskEditor > Container {
        width: 70;
        height: 24;
        border: thick $primary;
        background: $surface;
        padding: 1 2;
    }

    TaskEditor .title {
        text-align: center;
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
        width: 100%;
    }

    TaskEditor .subtitle {
        text-align: center;
        color: #888;
        margin-bottom: 1;
        width: 100%;
    }

    TaskEditor DataTable {
        height: 1fr;
        margin-bottom: 1;
    }

    TaskEditor DataTable > .datatable--header {
        background: $primary;
        color: white;
        text-style: bold;
    }

    TaskEditor DataTable > .datatable--cursor {
        background: $accent 40%;
    }

    TaskEditor .buttons {
        height: auto;
        align: center middle;
    }

    TaskEditor Button {
        margin: 0 1;
    }

    TaskEditor .hint {
        text-align: center;
        color: #666;
        margin-top: 1;
        width: 100%;
    }
    """

    BINDINGS = [
        Binding("n", "new_task", "New Task", priority=True),
        Binding("e", "edit_task", "Edit", priority=True),
        Binding("d", "delete_task", "Delete", priority=True),
        Binding("K", "move_up", "Move Up", priority=True),
        Binding("J", "move_down", "Move Down", priority=True),
        Binding("escape", "close", "Close", priority=True),
        Binding("q", "close", "Close", show=False, priority=True),
        # Vim navigation
        Binding("j", "cursor_down", "Down", show=False),
        Binding("k", "cursor_up", "Up", show=False),
    ]

    def __init__(
        self,
        routine_id: int,
        routine_name: str,
        db,  # RoutinesDatabase
        name: str | None = None,
        id: str | None = None,
    ) -> None:
        """Initialize the task editor.

        Args:
            routine_id: ID of the routine to edit.
            routine_name: Name of the routine.
            db: Database instance.
            name: Widget name.
            id: Widget ID.
        """
        super().__init__(name=name, id=id)
        self.routine_id = routine_id
        self.routine_name = routine_name
        self.db = db
        self.tasks: list[dict] = []

    def compose(self) -> ComposeResult:
        """Build the editor UI."""
        with Container():
            yield Label("Task Editor", classes="title")
            yield Label(f'Routine: "{self.routine_name}"', classes="subtitle")

            yield DataTable(id="task-table")

            with Horizontal(classes="buttons"):
                yield Button("New Task (n)", variant="primary", id="new")
                yield Button("Edit (e)", variant="default", id="edit")
                yield Button("Delete (d)", variant="error", id="delete")
                yield Button("Close (Esc)", variant="default", id="close")

            yield Label("K/J: reorder tasks | q: close", classes="hint")

    def on_mount(self) -> None:
        """Set up the table on mount."""
        table = self.query_one("#task-table", DataTable)
        table.add_column("#", key="order", width=4)
        table.add_column("Task Name", key="name", width=35)
        table.add_column("Type", key="type", width=12)
        table.add_column("Target", key="target", width=8)
        table.cursor_type = "row"
        table.zebra_stripes = True

        self._load_tasks()
        table.focus()

    def _load_tasks(self) -> None:
        """Load tasks from database."""
        self.tasks = self.db.get_tasks_by_routine(self.routine_id)
        self._populate_table()

    def _reload_preserving_cursor(self) -> None:
        """Reload tasks while preserving cursor position."""
        table = self.query_one("#task-table", DataTable)
        cursor_row = table.cursor_row
        self._load_tasks()
        if table.row_count > 0:
            table.move_cursor(row=min(cursor_row, table.row_count - 1))

    def _populate_table(self) -> None:
        """Populate the table with tasks."""
        table = self.query_one("#task-table", DataTable)
        table.clear()

        for i, task in enumerate(self.tasks):
            task_type = "Counter" if task["type"] == "counter" else "Checkbox"
            target = str(task["counter_target"]) if task["type"] == "counter" else "-"

            table.add_row(
                str(i + 1),
                task["name"][:33] + "…" if len(task["name"]) > 34 else task["name"],
                task_type,
                target,
                key=str(task["id"]),
            )

    def _get_selected_task_id(self) -> int | None:
        """Get the ID of the currently selected task."""
        table = self.query_one("#task-table", DataTable)
        if table.row_count == 0:
            return None

        try:
            row_key, _ = table.coordinate_to_cell_key(table.cursor_coordinate)
            return int(row_key.value)
        except Exception:
            return None

    def _get_selected_task_index(self) -> int | None:
        """Get the index of the currently selected task."""
        table = self.query_one("#task-table", DataTable)
        if table.row_count == 0:
            return None
        return table.cursor_row

    # ========================================================================
    # Button Handlers
    # ========================================================================

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "new":
            self.action_new_task()
        elif event.button.id == "edit":
            self.action_edit_task()
        elif event.button.id == "delete":
            self.action_delete_task()
        elif event.button.id == "close":
            self.action_close()

    # ========================================================================
    # Task CRUD Actions
    # ========================================================================

    def action_new_task(self) -> None:
        """Create a new task."""
        self.app.push_screen(
            TaskForm(title="New Task"),
            self._handle_task_created,
        )

    def _handle_task_created(self, result: Optional[dict]) -> None:
        """Handle new task creation."""
        if result:
            self.db.create_task(
                routine_id=self.routine_id,
                name=result["name"],
                task_type=result["type"],
                counter_target=result["counter_target"],
            )
            self.app.notify(f"Created task: {result['name']}")
            self._reload_preserving_cursor()

    def action_edit_task(self) -> None:
        """Edit the selected task."""
        task_id = self._get_selected_task_id()
        if task_id is None:
            self.app.notify("No task selected", severity="warning")
            return

        task = self.db.get_task(task_id)
        if task:
            self.app.push_screen(
                TaskForm(title="Edit Task", task_data=task),
                self._handle_task_updated,
            )

    def _handle_task_updated(self, result: Optional[dict]) -> None:
        """Handle task update."""
        if result and "id" in result:
            self.db.update_task(
                task_id=result["id"],
                name=result["name"],
                type=result["type"],
                counter_target=result["counter_target"],
            )
            self.app.notify(f"Updated task: {result['name']}")
            self._reload_preserving_cursor()

    def action_delete_task(self) -> None:
        """Delete the selected task."""
        task_id = self._get_selected_task_id()
        if task_id is None:
            self.app.notify("No task selected", severity="warning")
            return

        task = self.db.get_task(task_id)
        if task:
            self.app.push_screen(
                ConfirmDelete(
                    item_name=task["name"],
                    item_type="task",
                ),
                lambda confirmed: self._handle_delete_confirmed(confirmed, task_id),
            )

    def _handle_delete_confirmed(self, confirmed: bool, task_id: int) -> None:
        """Handle deletion confirmation."""
        if confirmed:
            self.db.delete_task(task_id)
            self.app.notify("Task deleted")
            self._reload_preserving_cursor()

    # ========================================================================
    # Reorder Actions
    # ========================================================================

    def action_move_up(self) -> None:
        """Move the selected task up."""
        task_index = self._get_selected_task_index()
        if task_index is None or task_index == 0:
            return

        task_id = self._get_selected_task_id()
        if task_id:
            self.db.reorder_task(task_id, task_index - 1)
            self._load_tasks()

            # Keep selection on the moved task
            table = self.query_one("#task-table", DataTable)
            table.move_cursor(row=task_index - 1)

    def action_move_down(self) -> None:
        """Move the selected task down."""
        task_index = self._get_selected_task_index()
        if task_index is None or task_index >= len(self.tasks) - 1:
            return

        task_id = self._get_selected_task_id()
        if task_id:
            self.db.reorder_task(task_id, task_index + 1)
            self._load_tasks()

            # Keep selection on the moved task
            table = self.query_one("#task-table", DataTable)
            table.move_cursor(row=task_index + 1)

    # ========================================================================
    # Navigation
    # ========================================================================

    def action_cursor_down(self) -> None:
        """Move cursor down."""
        table = self.query_one("#task-table", DataTable)
        table.action_cursor_down()

    def action_cursor_up(self) -> None:
        """Move cursor up."""
        table = self.query_one("#task-table", DataTable)
        table.action_cursor_up()

    def action_close(self) -> None:
        """Close the editor."""
        self.dismiss(None)
