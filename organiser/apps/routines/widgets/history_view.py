"""History view modal for viewing past executions."""

from typing import Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Label

from organiser.apps.routines.models import DEFAULT_CLEANUP_DAYS, Execution, calculate_progress
from organiser.apps.routines.widgets.confirm_delete import ConfirmDelete
from organiser.apps.routines.widgets.execution_view import ExecutionView


class BulkCleanupDialog(ModalScreen[Optional[int]]):
    """Dialog for configuring bulk cleanup."""

    DEFAULT_CSS = """
    BulkCleanupDialog {
        align: center middle;
    }

    BulkCleanupDialog > Container {
        width: 55;
        height: auto;
        border: thick $warning;
        background: $surface;
        padding: 1 2;
    }

    BulkCleanupDialog .title {
        text-align: center;
        text-style: bold;
        color: $warning;
        margin-bottom: 1;
        width: 100%;
    }

    BulkCleanupDialog .info {
        text-align: center;
        margin-bottom: 1;
        width: 100%;
    }

    BulkCleanupDialog .preview {
        text-align: center;
        color: $error;
        text-style: bold;
        margin-bottom: 1;
        width: 100%;
    }

    BulkCleanupDialog .note {
        text-align: center;
        color: #888;
        margin-bottom: 1;
        width: 100%;
    }

    BulkCleanupDialog .buttons {
        height: auto;
        align: center middle;
    }

    BulkCleanupDialog Button {
        margin: 0 1;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
    ]

    def __init__(self, count_to_delete: int, days: int = DEFAULT_CLEANUP_DAYS, **kwargs):
        super().__init__(**kwargs)
        self.count_to_delete = count_to_delete
        self.days = days

    def compose(self) -> ComposeResult:
        with Container():
            yield Label("Bulk Cleanup", classes="title")
            yield Label(
                f"Delete unlocked executions older than {self.days} days",
                classes="info",
            )
            yield Label(
                f"{self.count_to_delete} execution(s) will be deleted",
                classes="preview",
            )
            yield Label("Locked executions will be preserved", classes="note")

            with Horizontal(classes="buttons"):
                if self.count_to_delete > 0:
                    yield Button("Delete", variant="error", id="delete")
                yield Button("Cancel", variant="default", id="cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "delete":
            self.dismiss(self.days)
        else:
            self.dismiss(None)

    def action_cancel(self) -> None:
        self.dismiss(None)


class HistoryView(ModalScreen[None]):
    """Modal screen for viewing execution history."""

    DEFAULT_CSS = """
    HistoryView {
        align: center middle;
    }

    HistoryView > Container {
        width: 80;
        height: 26;
        border: thick $primary;
        background: $surface;
        padding: 1 2;
    }

    HistoryView .title {
        text-align: center;
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
        width: 100%;
    }

    HistoryView .subtitle {
        text-align: center;
        color: #888;
        margin-bottom: 1;
        width: 100%;
    }

    HistoryView DataTable {
        height: 1fr;
        margin-bottom: 1;
    }

    HistoryView DataTable > .datatable--header {
        background: $primary;
        color: white;
        text-style: bold;
    }

    HistoryView DataTable > .datatable--cursor {
        background: $accent 40%;
    }

    HistoryView .buttons {
        height: auto;
        align: center middle;
    }

    HistoryView Button {
        margin: 0 1;
    }

    HistoryView .hint {
        text-align: center;
        color: #666;
        margin-top: 1;
        width: 100%;
    }
    """

    BINDINGS = [
        Binding("enter", "open_execution", "Open", priority=True),
        Binding("d", "delete_execution", "Delete", priority=True),
        Binding("D", "bulk_cleanup", "Bulk Cleanup", priority=True),
        Binding("l", "toggle_lock", "Lock", priority=True),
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
        """Initialize the history view.

        Args:
            routine_id: ID of the routine.
            routine_name: Name of the routine.
            db: Database instance.
            name: Widget name.
            id: Widget ID.
        """
        super().__init__(name=name, id=id)
        self.routine_id = routine_id
        self.routine_name = routine_name
        self.db = db
        self.executions: list[dict] = []

    def compose(self) -> ComposeResult:
        """Build the view UI."""
        with Container():
            yield Label("Execution History", classes="title")
            yield Label(f'Routine: "{self.routine_name}"', classes="subtitle")

            yield DataTable(id="history-table")

            with Horizontal(classes="buttons"):
                yield Button("Open (Enter)", variant="primary", id="open")
                yield Button("Lock (l)", variant="warning", id="lock")
                yield Button("Delete (d)", variant="error", id="delete")
                yield Button("Cleanup (D)", variant="default", id="cleanup")
                yield Button("Close (Esc)", variant="default", id="close")

            yield Label("l: lock/unlock | Locked (🔒) preserved during cleanup | q: close", classes="hint")

    def on_mount(self) -> None:
        """Set up the view on mount."""
        table = self.query_one("#history-table", DataTable)
        table.add_column("", key="lock", width=3)
        table.add_column("Name", key="name", width=20)
        table.add_column("Started", key="started", width=20)
        table.add_column("Status", key="status", width=12)
        table.add_column("Progress", key="progress", width=10)
        table.cursor_type = "row"
        table.zebra_stripes = True

        self._load_history()
        table.focus()

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Handle Enter key on the history table."""
        self.action_open_execution()

    def _load_history(self) -> None:
        """Load execution history from database."""
        self.executions = self.db.get_execution_history(self.routine_id)
        self._populate_table()

    def _reload_preserving_cursor(self) -> None:
        """Reload history while preserving cursor position."""
        table = self.query_one("#history-table", DataTable)
        cursor_row = table.cursor_row
        self._load_history()
        if table.row_count > 0:
            table.move_cursor(row=min(cursor_row, table.row_count - 1))

    def _populate_table(self) -> None:
        """Populate the history table."""
        table = self.query_one("#history-table", DataTable)
        table.clear()

        for execution in self.executions:
            lock_icon = "🔒" if execution.get("is_locked") else ""
            name = execution["name"]
            if len(name) > 18:
                name = name[:16] + "…"

            # Format date
            started = execution.get("started_at", "")
            if started:
                try:
                    # Parse and format nicely
                    from datetime import datetime
                    dt = datetime.fromisoformat(started)
                    started = dt.strftime("%Y-%m-%d %H:%M")
                except:
                    pass

            # Status
            if execution.get("completed_at"):
                status = "✓ Complete"
            else:
                status = "In Progress"

            # Progress - calculate from items
            items = self.db.get_execution_items(execution["id"])
            from organiser.apps.routines.models import ExecutionItem
            execution_items = [ExecutionItem.from_dict(item) for item in items]
            progress = calculate_progress(execution_items)
            progress_str = f"{progress:.0f}%"

            table.add_row(
                lock_icon,
                name,
                started,
                status,
                progress_str,
                key=str(execution["id"]),
            )

    def _get_selected_execution_id(self) -> int | None:
        """Get the ID of the currently selected execution."""
        table = self.query_one("#history-table", DataTable)
        if table.row_count == 0:
            return None

        try:
            row_key, _ = table.coordinate_to_cell_key(table.cursor_coordinate)
            return int(row_key.value)
        except Exception:
            return None

    def _get_selected_execution(self) -> dict | None:
        """Get the currently selected execution."""
        exec_id = self._get_selected_execution_id()
        if exec_id is None:
            return None

        for execution in self.executions:
            if execution["id"] == exec_id:
                return execution
        return None

    # ========================================================================
    # Button Handlers
    # ========================================================================

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "open":
            self.action_open_execution()
        elif event.button.id == "lock":
            self.action_toggle_lock()
        elif event.button.id == "delete":
            self.action_delete_execution()
        elif event.button.id == "cleanup":
            self.action_bulk_cleanup()
        elif event.button.id == "close":
            self.action_close()

    # ========================================================================
    # Actions
    # ========================================================================

    def action_open_execution(self) -> None:
        """Open the selected execution."""
        exec_id = self._get_selected_execution_id()
        if exec_id is None:
            self.app.notify("No execution selected", severity="warning")
            return

        self.app.push_screen(
            ExecutionView(execution_id=exec_id, db=self.db),
            lambda _: self._load_history(),
        )

    def action_delete_execution(self) -> None:
        """Delete the selected execution."""
        execution = self._get_selected_execution()
        if execution is None:
            self.app.notify("No execution selected", severity="warning")
            return

        if execution.get("is_locked"):
            self.app.notify("Cannot delete locked execution", severity="warning")
            return

        self.app.push_screen(
            ConfirmDelete(
                item_name=execution["name"],
                item_type="execution",
            ),
            lambda confirmed: self._handle_delete(confirmed, execution["id"]),
        )

    def _handle_delete(self, confirmed: bool, execution_id: int) -> None:
        """Handle deletion confirmation."""
        if confirmed:
            result = self.db.delete_execution(execution_id)
            if result:
                self.app.notify("Execution deleted")
            else:
                self.app.notify("Could not delete (may be locked)", severity="error")
            self._reload_preserving_cursor()

    def action_bulk_cleanup(self) -> None:
        """Run bulk cleanup."""
        # First count how many would be deleted
        from datetime import datetime, timedelta
        cutoff = datetime.now() - timedelta(days=DEFAULT_CLEANUP_DAYS)

        # Count old unlocked executions for this routine
        count = 0
        for execution in self.executions:
            if execution.get("is_locked"):
                continue
            started = execution.get("started_at", "")
            try:
                dt = datetime.fromisoformat(started)
                if dt < cutoff:
                    count += 1
            except:
                pass

        self.app.push_screen(
            BulkCleanupDialog(count_to_delete=count),
            self._handle_bulk_cleanup,
        )

    def _handle_bulk_cleanup(self, days: Optional[int]) -> None:
        """Handle bulk cleanup confirmation."""
        if days is not None:
            deleted = self.db.cleanup_old_executions(days=days)
            self.app.notify(f"Deleted {deleted} old execution(s)")
            self._reload_preserving_cursor()

    def action_toggle_lock(self) -> None:
        """Toggle lock status of the selected execution."""
        execution = self._get_selected_execution()
        if execution is None:
            self.app.notify("No execution selected", severity="warning")
            return

        is_locked = execution.get("is_locked", False)
        self.db.update_execution(execution["id"], is_locked=not is_locked)

        if is_locked:
            self.app.notify("Execution unlocked")
        else:
            self.app.notify("Execution locked 🔒")

        self._reload_preserving_cursor()

    # ========================================================================
    # Navigation
    # ========================================================================

    def action_cursor_down(self) -> None:
        """Move cursor down."""
        table = self.query_one("#history-table", DataTable)
        table.action_cursor_down()

    def action_cursor_up(self) -> None:
        """Move cursor up."""
        table = self.query_one("#history-table", DataTable)
        table.action_cursor_up()

    def action_close(self) -> None:
        """Close the view."""
        self.dismiss(None)
