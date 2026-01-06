"""Execution view modal for running through a routine."""

from typing import Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Input, Label, ProgressBar

from organiser.apps.routines.models import ExecutionItem, calculate_progress


class RenameDialog(ModalScreen[Optional[str]]):
    """Simple dialog for renaming an execution."""

    DEFAULT_CSS = """
    RenameDialog {
        align: center middle;
    }

    RenameDialog > Container {
        width: 50;
        height: auto;
        border: thick $primary;
        background: $surface;
        padding: 1 2;
    }

    RenameDialog .title {
        text-align: center;
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
        width: 100%;
    }

    RenameDialog Input {
        margin-bottom: 1;
    }

    RenameDialog .buttons {
        height: auto;
        align: center middle;
    }

    RenameDialog Button {
        margin: 0 1;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        ("enter", "submit", "Save"),
    ]

    def __init__(self, current_name: str, **kwargs):
        super().__init__(**kwargs)
        self.current_name = current_name

    def compose(self) -> ComposeResult:
        with Container():
            yield Label("Rename Execution", classes="title")
            yield Input(value=self.current_name, id="name")
            with Horizontal(classes="buttons"):
                yield Button("Save", variant="primary", id="save")
                yield Button("Cancel", variant="default", id="cancel")

    def on_mount(self) -> None:
        self.query_one("#name", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save":
            self.action_submit()
        else:
            self.action_cancel()

    def action_submit(self) -> None:
        name = self.query_one("#name", Input).value.strip()
        if name:
            self.dismiss(name)
        else:
            self.dismiss(None)

    def action_cancel(self) -> None:
        self.dismiss(None)


class ExecutionView(ModalScreen[None]):
    """Modal screen for executing a routine."""

    DEFAULT_CSS = """
    ExecutionView {
        align: center middle;
    }

    ExecutionView > Container {
        width: 75;
        height: 28;
        border: thick $primary;
        background: $surface;
        padding: 1 2;
    }

    ExecutionView .header-row {
        height: auto;
        margin-bottom: 1;
    }

    ExecutionView .title {
        text-style: bold;
        color: $primary;
    }

    ExecutionView .subtitle {
        color: #888;
    }

    ExecutionView .progress-section {
        height: auto;
        margin-bottom: 1;
        padding: 0 1;
    }

    ExecutionView .progress-label {
        text-align: center;
        width: 100%;
        margin-bottom: 0;
    }

    ExecutionView ProgressBar {
        width: 100%;
    }

    ExecutionView ProgressBar Bar {
        width: 1fr;
    }

    ExecutionView ProgressBar Bar > .bar--bar {
        color: $success;
    }

    ExecutionView DataTable {
        height: 1fr;
        margin-bottom: 1;
    }

    ExecutionView DataTable > .datatable--header {
        background: $primary;
        color: white;
        text-style: bold;
    }

    ExecutionView DataTable > .datatable--cursor {
        background: $accent 40%;
    }

    ExecutionView .buttons {
        height: auto;
        align: center middle;
    }

    ExecutionView Button {
        margin: 0 1;
    }

    ExecutionView .hint {
        text-align: center;
        color: #666;
        margin-top: 1;
        width: 100%;
    }

    ExecutionView .lock-indicator {
        color: $warning;
        text-style: bold;
    }

    ExecutionView .complete-indicator {
        color: $success;
        text-style: bold;
    }
    """

    BINDINGS = [
        Binding("enter", "toggle_done", "Done", priority=True),
        Binding("space", "toggle_done", "Done", show=False, priority=True),
        Binding("s", "toggle_skip", "Skip", priority=True),
        Binding("+", "increment", "+1", priority=True),
        Binding("=", "increment", "+1", show=False, priority=True),
        Binding("u", "increment", "+1", show=False, priority=True),
        Binding("-", "decrement", "-1", priority=True),
        Binding("r", "decrement", "-1", show=False, priority=True),
        Binding("U", "increment_five", "+5", priority=True),
        Binding("R", "decrement_five", "-5", priority=True),
        Binding("escape", "close", "Close", priority=True),
        Binding("q", "close", "Close", show=False, priority=True),
        # Vim navigation
        Binding("j", "cursor_down", "Down", show=False),
        Binding("k", "cursor_up", "Up", show=False),
    ]

    def __init__(
        self,
        execution_id: int,
        db,  # RoutinesDatabase
        name: str | None = None,
        id: str | None = None,
    ) -> None:
        """Initialize the execution view.

        Args:
            execution_id: ID of the execution.
            db: Database instance.
            name: Widget name.
            id: Widget ID.
        """
        super().__init__(name=name, id=id)
        self.execution_id = execution_id
        self.db = db
        self.execution: dict = {}
        self.items: list[dict] = []

    def compose(self) -> ComposeResult:
        """Build the view UI."""
        with Container():
            with Horizontal(classes="header-row"):
                yield Label("Execution", classes="title", id="title")
                yield Label("", classes="subtitle", id="subtitle")
                yield Label("", classes="lock-indicator", id="lock-indicator")

            with Vertical(classes="progress-section"):
                yield Label("Progress: 0%", id="progress-label", classes="progress-label")
                yield ProgressBar(total=100, show_eta=False, id="progress-bar")

            yield DataTable(id="item-table")

            with Horizontal(classes="buttons"):
                yield Button("Done (Enter)", variant="primary", id="done")
                yield Button("Skip (s)", variant="warning", id="skip")
                yield Button("+1 (u)", variant="default", id="increment")
                yield Button("-1 (r)", variant="default", id="decrement")
                yield Button("Close (q)", variant="default", id="close")

            yield Label("Enter: done | s: skip | u/r: ±1 | U/R: ±5 | q: close", classes="hint")

    def on_mount(self) -> None:
        """Set up the view on mount."""
        table = self.query_one("#item-table", DataTable)
        table.add_column("Status", key="status", width=10)
        table.add_column("Task", key="task", width=40)
        table.add_column("Progress", key="progress", width=12)
        table.cursor_type = "row"
        table.zebra_stripes = True

        self._load_execution()
        table.focus()

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Handle Enter key on the item table."""
        self.action_toggle_done()

    def _load_execution(self) -> None:
        """Load execution and items from database."""
        self.execution = self.db.get_execution(self.execution_id)
        self.items = self.db.get_execution_items(self.execution_id)
        self._update_display()

    def _reload_preserving_cursor(self) -> None:
        """Reload execution data while preserving cursor position."""
        table = self.query_one("#item-table", DataTable)
        cursor_row = table.cursor_row
        self._load_execution()
        # Restore cursor position (clamped to valid range)
        if table.row_count > 0:
            table.move_cursor(row=min(cursor_row, table.row_count - 1))

    def _update_display(self) -> None:
        """Update all display elements."""
        if not self.execution:
            return

        # Update title and subtitle
        title_label = self.query_one("#title", Label)
        subtitle_label = self.query_one("#subtitle", Label)
        lock_indicator = self.query_one("#lock-indicator", Label)

        title_label.update(f"Execution: {self.execution['name']}")

        # Get routine name
        routine = self.db.get_routine(self.execution["routine_id"])
        if routine:
            subtitle_label.update(f"({routine['name']})")

        # Lock indicator
        if self.execution.get("is_locked"):
            lock_indicator.update(" 🔒 LOCKED")
        else:
            lock_indicator.update("")

        # Calculate and display progress
        execution_items = [ExecutionItem.from_dict(item) for item in self.items]
        progress = calculate_progress(execution_items)

        progress_label = self.query_one("#progress-label", Label)
        progress_bar = self.query_one("#progress-bar", ProgressBar)

        progress_label.update(f"Progress: {progress:.0f}%")
        progress_bar.progress = progress

        # Check if complete
        if progress >= 100:
            progress_label.update(f"Progress: {progress:.0f}% ✓ COMPLETE")

        # Populate table
        self._populate_table()

    def _populate_table(self) -> None:
        """Populate the items table."""
        table = self.query_one("#item-table", DataTable)
        table.clear()

        for item in self.items:
            status = item["status"]
            task_name = item.get("task_name", "Unknown")
            task_type = item.get("task_type", "checkbox")

            # Status display
            if status == "done":
                status_display = "✓ Done"
            elif status == "skipped":
                status_display = "⊘ Skipped"
            else:
                status_display = "○ Pending"

            # Progress display for counter tasks
            if task_type == "counter":
                counter_value = item.get("counter_value", 0)
                counter_target = item.get("counter_target", 1)
                progress_display = f"{counter_value}/{counter_target}"
            else:
                progress_display = "-"

            # Truncate task name
            if len(task_name) > 38:
                task_name = task_name[:36] + "…"

            table.add_row(
                status_display,
                task_name,
                progress_display,
                key=str(item["id"]),
            )

    def _get_selected_item_id(self) -> int | None:
        """Get the ID of the currently selected item."""
        table = self.query_one("#item-table", DataTable)
        if table.row_count == 0:
            return None

        try:
            row_key, _ = table.coordinate_to_cell_key(table.cursor_coordinate)
            return int(row_key.value)
        except Exception:
            return None

    def _get_selected_item(self) -> dict | None:
        """Get the currently selected item."""
        item_id = self._get_selected_item_id()
        if item_id is None:
            return None

        for item in self.items:
            if item["id"] == item_id:
                return item
        return None

    # ========================================================================
    # Button Handlers
    # ========================================================================

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "done":
            self.action_toggle_done()
        elif event.button.id == "skip":
            self.action_toggle_skip()
        elif event.button.id == "increment":
            self.action_increment()
        elif event.button.id == "decrement":
            self.action_decrement()
        elif event.button.id == "close":
            self.action_close()

    # ========================================================================
    # Item Actions
    # ========================================================================

    def action_toggle_done(self) -> None:
        """Toggle done status of the selected item."""
        item = self._get_selected_item()
        if item is None:
            return

        # Toggle between pending and done
        current_status = item["status"]
        if current_status == "done":
            new_status = "pending"
        else:
            new_status = "done"

        self.db.update_item_status(item["id"], new_status)
        self._reload_preserving_cursor()
        self._check_completion()

    def action_toggle_skip(self) -> None:
        """Toggle skip status of the selected item."""
        item = self._get_selected_item()
        if item is None:
            return

        # Toggle between current status and skipped
        current_status = item["status"]
        if current_status == "skipped":
            new_status = "pending"
        else:
            new_status = "skipped"

        self.db.update_item_status(item["id"], new_status)
        self._reload_preserving_cursor()
        self._check_completion()

    def _check_completion(self) -> None:
        """Check if all items are done/skipped and mark execution complete."""
        execution_items = [ExecutionItem.from_dict(i) for i in self.items]
        progress = calculate_progress(execution_items)
        if progress >= 100 and not self.execution.get("completed_at"):
            self.db.complete_execution(self.execution_id)
            self.app.notify("Execution complete! 🎉", severity="information")
            self._reload_preserving_cursor()

    def action_increment(self) -> None:
        """Increment counter for the selected item by 1."""
        self._change_counter(1)

    def action_decrement(self) -> None:
        """Decrement counter for the selected item by 1."""
        self._change_counter(-1)

    def action_increment_five(self) -> None:
        """Increment counter for the selected item by up to 5."""
        self._change_counter(5)

    def action_decrement_five(self) -> None:
        """Decrement counter for the selected item by up to 5."""
        self._change_counter(-5)

    def _change_counter(self, delta: int) -> None:
        """Change counter value by delta (clamped to valid range).

        Args:
            delta: Amount to change (positive or negative).
        """
        item = self._get_selected_item()
        if item is None:
            return

        if item.get("task_type") != "counter":
            self.app.notify("Not a counter task", severity="warning")
            return

        current = item.get("counter_value", 0)
        target = item.get("counter_target", 1)

        # Calculate new value, clamped to [0, target]
        new_value = max(0, min(target, current + delta))

        if new_value != current:
            self.db.update_item_counter(item["id"], new_value)

            # Auto-mark as done when target reached, or pending if dropped below
            if new_value >= target and item["status"] != "done":
                self.db.update_item_status(item["id"], "done")
            elif new_value < target and item["status"] == "done":
                self.db.update_item_status(item["id"], "pending")

            self._reload_preserving_cursor()
            self._check_completion()

    # ========================================================================
    # Execution Actions
    # ========================================================================

    def action_rename(self) -> None:
        """Rename the execution."""
        current_name = self.execution.get("name", "")
        self.app.push_screen(
            RenameDialog(current_name=current_name),
            self._handle_rename,
        )

    def _handle_rename(self, new_name: Optional[str]) -> None:
        """Handle rename dialog result."""
        if new_name:
            self.db.update_execution(self.execution_id, name=new_name)
            self.app.notify(f"Renamed to: {new_name}")
            self._load_execution()

    # ========================================================================
    # Navigation
    # ========================================================================

    def action_cursor_down(self) -> None:
        """Move cursor down."""
        table = self.query_one("#item-table", DataTable)
        table.action_cursor_down()

    def action_cursor_up(self) -> None:
        """Move cursor up."""
        table = self.query_one("#item-table", DataTable)
        table.action_cursor_up()

    def action_close(self) -> None:
        """Close the view."""
        self.dismiss(None)
