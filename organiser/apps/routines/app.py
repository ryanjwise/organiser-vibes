"""Main Routines application."""

from pathlib import Path
from typing import Optional

from textual import on, work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.message import Message
from textual.widgets import DataTable, Footer, Header, Static

from organiser.apps.routines.database import RoutinesDatabase
from organiser.apps.routines.widgets.active_executions_table import ActiveExecutionsTable
from organiser.core.base_app import BaseOrganiserApp
from organiser.core.mixins import VimNavigationMixin
from organiser.core.widgets import ConfirmDelete
from organiser.apps.routines.widgets.execution_view import ExecutionView
from organiser.apps.routines.widgets.history_view import HistoryView
from organiser.apps.routines.widgets.routine_form import RoutineForm
from organiser.apps.routines.widgets.routine_table import RoutineTable
from organiser.apps.routines.widgets.task_editor import TaskEditor


class RoutinesApp(BaseOrganiserApp, VimNavigationMixin):
    """Routines app - Daily check-in and progress tracker.

    Uses message passing pattern for thread-safe UI updates.
    """

    # Custom messages for thread-safe data passing
    class RoutinesLoaded(Message):
        """Message sent when routines data is loaded from database."""

        def __init__(self, routines: list[dict], active_executions: list[dict]) -> None:
            self.routines = routines
            self.active_executions = active_executions
            super().__init__()

    TITLE = "Routines"
    CSS_PATH = Path(__file__).parent / "styles.tcss"

    BINDINGS = [
        Binding("n", "new_routine", "New"),
        Binding("e", "edit_routine", "Edit"),
        Binding("d", "delete_routine", "Delete"),
        Binding("f", "toggle_favorite", "Favorite"),
        Binding("t", "edit_tasks", "Tasks"),
        # Note: Enter is handled via RowSelected events, not binding
        # This prevents double-triggering when DataTable emits RowSelected
        Binding("h", "view_history", "History"),
        Binding("q", "quit", "Quit"),
        *VimNavigationMixin.VIM_BINDINGS,
    ]

    def __init__(self, db_path: str = "data/organiser.db"):
        """Initialize the app.

        Args:
            db_path: Path to the database file.
        """
        super().__init__()
        self.db = RoutinesDatabase(db_path)
        self._load_worker = None  # Track current worker for cancellation
        self._saved_focus: str | None = None  # Track focused table ID for restore
        self._saved_cursor: int = 0  # Track cursor position for restore

    def compose(self) -> ComposeResult:
        """Build the app UI."""
        yield Header()
        yield Vertical(
            Static("In Progress", classes="active-executions-title"),
            ActiveExecutionsTable(id="active-table"),
            id="active-section",
            classes="active-executions",
        )
        yield RoutineTable(id="routine-table")
        yield Footer()

    def on_mount(self) -> None:
        """Set up the app on mount."""
        self.sub_title = "Daily check-in & progress tracker"
        # Hide active section initially until we know there are active executions
        self.query_one("#active-section").display = False
        self.load_routines()

    @on(DataTable.RowSelected, "#routine-table")
    def on_routine_selected(self, event: DataTable.RowSelected) -> None:
        """Handle Enter key on a routine row - start execution."""
        if not self._on_main_screen():
            return
        self.action_start_execution()

    @on(DataTable.RowSelected, "#active-table")
    def on_active_execution_selected(self, event: DataTable.RowSelected) -> None:
        """Handle Enter key on an active execution row - resume it."""
        if not self._on_main_screen():
            return
        active_table = self.query_one("#active-table", ActiveExecutionsTable)
        execution_id = active_table.get_selected_execution_id()
        if execution_id is not None:
            self._show_execution_view(execution_id)

    def _on_main_screen(self) -> bool:
        """Check if we're on the main screen (no modals open)."""
        return len(self.screen_stack) == 1

    def _routine_table_focused(self) -> bool:
        """Check if the routine table is currently focused."""
        routine_table = self.query_one("#routine-table", RoutineTable)
        return self.focused == routine_table

    def _active_table_focused(self) -> bool:
        """Check if the active executions table is currently focused."""
        active_table = self.query_one("#active-table", ActiveExecutionsTable)
        return self.focused == active_table

    def check_action(self, action: str, parameters: tuple) -> bool | None:
        """Control which actions are available based on context.

        This affects both action execution and footer display.
        """
        # Actions only available when routine table is focused
        routine_only_actions = {
            "edit_routine",
            "toggle_favorite",
            "edit_tasks",
            "view_history",
        }

        if action in routine_only_actions:
            return self._routine_table_focused()

        return True  # All other actions are available

    def watch_focused(self, focused) -> None:
        """Update footer when focus changes between tables."""
        # Refresh bindings display when focus changes
        self.refresh_bindings()

    def load_routines(self) -> None:
        """Load routines from the database.

        Uses worker cancellation to prevent overlapping updates.
        Saves and restores focus/cursor position.
        """
        # Save current focus and cursor position
        focused = self.focused
        if isinstance(focused, DataTable):
            self._saved_focus = focused.id
            self._saved_cursor = focused.cursor_row
        else:
            self._saved_focus = None
            self._saved_cursor = 0

        # Cancel any existing worker to prevent race conditions
        if self._load_worker is not None and self._load_worker.is_running:
            self._load_worker.cancel()
        self._load_worker = self._load_routines_worker()

    @work(thread=True)
    def _load_routines_worker(self):
        """Worker to load routines in background thread.

        Uses message passing for thread-safe UI updates.
        """
        routines = self.db.get_all_routines()
        active_executions = self.db.get_active_executions()
        # Post message instead of calling UI methods directly
        self.post_message(self.RoutinesLoaded(routines, active_executions))

    @on(RoutinesLoaded)
    def _handle_routines_loaded(self, event: RoutinesLoaded) -> None:
        """Handle loaded routines data on the main thread.

        This ensures all UI updates happen on the main thread.
        Restores focus and cursor position from before reload.
        """
        routines = event.routines
        active_executions = event.active_executions

        # Update routine table
        routine_table = self.query_one("#routine-table", RoutineTable)
        routine_table.populate(routines)

        # Update active executions table
        active_section = self.query_one("#active-section")
        active_table = self.query_one("#active-table", ActiveExecutionsTable)

        if active_executions:
            active_table.populate(active_executions)
            active_section.display = True
        else:
            active_section.display = False

        # Restore focus and cursor position
        if self._on_main_screen():
            self.call_after_refresh(self._restore_focus)

        # Update subtitle with count
        count = len(routines)
        favorites = sum(1 for r in routines if r.get("is_favorite"))
        if count == 0:
            self.sub_title = "No routines yet - press 'n' to create one"
        elif favorites > 0:
            self.sub_title = f"{count} routine{'s' if count != 1 else ''} ({favorites} favorite{'s' if favorites != 1 else ''})"
        else:
            self.sub_title = f"{count} routine{'s' if count != 1 else ''}"

    def _restore_focus(self) -> None:
        """Restore focus and cursor position after reload."""
        if not self._on_main_screen():
            return

        active_table = self.query_one("#active-table", ActiveExecutionsTable)
        routine_table = self.query_one("#routine-table", RoutineTable)
        active_section = self.query_one("#active-section")

        # Determine which table to focus
        if self._saved_focus == "active-table" and active_section.display:
            # Restore to active table if it still exists and is visible
            active_table.focus()
            if active_table.row_count > 0:
                row = min(self._saved_cursor, active_table.row_count - 1)
                active_table.move_cursor(row=row)
        elif self._saved_focus == "routine-table":
            # Restore to routine table
            routine_table.focus()
            if routine_table.row_count > 0:
                row = min(self._saved_cursor, routine_table.row_count - 1)
                routine_table.move_cursor(row=row)
        elif active_section.display:
            # Default: focus active table if visible
            active_table.focus()
        else:
            # Default: focus routine table
            routine_table.focus()

    # ========================================================================
    # Routine CRUD Actions
    # ========================================================================

    def action_new_routine(self) -> None:
        """Create a new routine."""
        if not self._on_main_screen():
            return
        self.push_screen(
            RoutineForm(title="New Routine"),
            self._handle_routine_created,
        )

    def _handle_routine_created(self, result: Optional[dict]) -> None:
        """Handle new routine creation.

        Args:
            result: Form result or None if cancelled.
        """
        if result:
            self._create_routine_worker(result)

    @work(thread=True)
    def _create_routine_worker(self, data: dict) -> None:
        """Worker to create routine in background thread."""
        routine_id = self.db.create_routine(
            name=data["name"],
            description=data.get("description"),
            is_favorite=data.get("is_favorite", False),
        )
        self.call_from_thread(self.notify, f"Created routine: {data['name']}")
        self.call_from_thread(self.load_routines)

    def action_edit_routine(self) -> None:
        """Edit the selected routine."""
        if not self._on_main_screen() or not self._routine_table_focused():
            return
        table = self.query_one("#routine-table", RoutineTable)
        routine_id = table.get_selected_routine_id()

        if routine_id is None:
            self.notify("No routine selected", severity="warning")
            return

        self._load_routine_for_edit(routine_id)

    @work(thread=True)
    def _load_routine_for_edit(self, routine_id: int) -> None:
        """Load routine data for editing."""
        routine = self.db.get_routine(routine_id)
        if routine:
            self.call_from_thread(self._show_edit_form, routine)
        else:
            self.call_from_thread(self.notify, "Routine not found", severity="error")

    def _show_edit_form(self, routine: dict) -> None:
        """Show the edit form with routine data."""
        self.push_screen(
            RoutineForm(title="Edit Routine", routine_data=routine),
            self._handle_routine_updated,
        )

    def _handle_routine_updated(self, result: Optional[dict]) -> None:
        """Handle routine update.

        Args:
            result: Form result or None if cancelled.
        """
        if result and "id" in result:
            self._update_routine_worker(result)

    @work(thread=True)
    def _update_routine_worker(self, data: dict) -> None:
        """Worker to update routine in background thread."""
        self.db.update_routine(
            routine_id=data["id"],
            name=data["name"],
            description=data.get("description"),
            is_favorite=data.get("is_favorite", False),
        )
        self.call_from_thread(self.notify, f"Updated routine: {data['name']}")
        self.call_from_thread(self.load_routines)

    def action_delete_routine(self) -> None:
        """Delete the selected routine or execution based on focus."""
        if not self._on_main_screen():
            return

        # Check if active executions table is focused
        active_table = self.query_one("#active-table", ActiveExecutionsTable)
        if self.focused == active_table:
            execution_id = active_table.get_selected_execution_id()
            if execution_id is None:
                self.notify("No execution selected", severity="warning")
                return
            self._load_execution_for_delete(execution_id)
            return

        table = self.query_one("#routine-table", RoutineTable)
        routine_id = table.get_selected_routine_id()

        if routine_id is None:
            self.notify("No routine selected", severity="warning")
            return

        self._load_routine_for_delete(routine_id)

    @work(thread=True)
    def _load_routine_for_delete(self, routine_id: int) -> None:
        """Load routine data for deletion confirmation."""
        routine = self.db.get_routine(routine_id)
        if routine:
            self.call_from_thread(self._show_delete_confirm, routine)
        else:
            self.call_from_thread(self.notify, "Routine not found", severity="error")

    def _show_delete_confirm(self, routine: dict) -> None:
        """Show deletion confirmation dialog."""
        self.push_screen(
            ConfirmDelete(
                item_name=routine["name"],
                item_type="routine",
                warning="This will delete all tasks and executions!",
            ),
            lambda confirmed: self._handle_delete_confirmed(confirmed, routine["id"]),
        )

    def _handle_delete_confirmed(self, confirmed: bool, routine_id: int) -> None:
        """Handle deletion confirmation.

        Args:
            confirmed: Whether deletion was confirmed.
            routine_id: ID of the routine to delete.
        """
        if confirmed:
            self._delete_routine_worker(routine_id)

    @work(thread=True)
    def _delete_routine_worker(self, routine_id: int) -> None:
        """Worker to delete routine in background thread."""
        self.db.delete_routine(routine_id)
        self.call_from_thread(self.notify, "Routine deleted")
        self.call_from_thread(self.load_routines)

    @work(thread=True)
    def _load_execution_for_delete(self, execution_id: int) -> None:
        """Load execution data for deletion confirmation."""
        execution = self.db.get_execution(execution_id)
        if execution:
            self.call_from_thread(self._show_execution_delete_confirm, execution)
        else:
            self.call_from_thread(self.notify, "Execution not found", severity="error")

    def _show_execution_delete_confirm(self, execution: dict) -> None:
        """Show deletion confirmation dialog for an execution."""
        if execution.get("is_locked"):
            self.notify("Cannot delete locked execution", severity="warning")
            return

        self.push_screen(
            ConfirmDelete(
                item_name=execution["name"],
                item_type="execution",
            ),
            lambda confirmed: self._handle_execution_delete_confirmed(confirmed, execution["id"]),
        )

    def _handle_execution_delete_confirmed(self, confirmed: bool, execution_id: int) -> None:
        """Handle execution deletion confirmation."""
        if confirmed:
            self._delete_execution_worker(execution_id)

    @work(thread=True)
    def _delete_execution_worker(self, execution_id: int) -> None:
        """Worker to delete execution in background thread."""
        result = self.db.delete_execution(execution_id)
        if result:
            self.call_from_thread(self.notify, "Execution deleted")
        else:
            self.call_from_thread(self.notify, "Could not delete (may be locked)", severity="error")
        self.call_from_thread(self.load_routines)

    def action_toggle_favorite(self) -> None:
        """Toggle favorite status of the selected routine."""
        if not self._on_main_screen() or not self._routine_table_focused():
            return
        table = self.query_one("#routine-table", RoutineTable)
        routine_id = table.get_selected_routine_id()

        if routine_id is None:
            self.notify("No routine selected", severity="warning")
            return

        self._toggle_favorite_worker(routine_id)

    @work(thread=True)
    def _toggle_favorite_worker(self, routine_id: int) -> None:
        """Worker to toggle favorite in background thread."""
        self.db.toggle_favorite(routine_id)
        self.call_from_thread(self.load_routines)

    # ========================================================================
    # Navigation Actions
    # ========================================================================

    def _get_navigation_table(self) -> DataTable | None:
        """Get the table for vim navigation (VimNavigationMixin).

        Returns the currently focused DataTable, supporting multi-table navigation.
        """
        focused = self.focused
        if isinstance(focused, DataTable):
            return focused
        return None

    # ========================================================================
    # Placeholder Actions (to be implemented in later phases)
    # ========================================================================

    def action_edit_tasks(self) -> None:
        """Edit tasks for the selected routine."""
        if not self._on_main_screen() or not self._routine_table_focused():
            return
        table = self.query_one("#routine-table", RoutineTable)
        routine_id = table.get_selected_routine_id()

        if routine_id is None:
            self.notify("No routine selected", severity="warning")
            return

        self._load_routine_for_tasks(routine_id)

    @work(thread=True)
    def _load_routine_for_tasks(self, routine_id: int) -> None:
        """Load routine data for task editing."""
        routine = self.db.get_routine(routine_id)
        if routine:
            self.call_from_thread(self._show_task_editor, routine)
        else:
            self.call_from_thread(self.notify, "Routine not found", severity="error")

    def _show_task_editor(self, routine: dict) -> None:
        """Show the task editor for a routine."""
        self.push_screen(
            TaskEditor(
                routine_id=routine["id"],
                routine_name=routine["name"],
                db=self.db,
            ),
            self._handle_task_editor_closed,
        )

    def _handle_task_editor_closed(self, result) -> None:
        """Handle task editor closing - reload to update task counts."""
        self.load_routines()

    def action_start_execution(self) -> None:
        """Start a new execution of the selected routine."""
        if not self._on_main_screen() or not self._routine_table_focused():
            return
        table = self.query_one("#routine-table", RoutineTable)
        routine_id = table.get_selected_routine_id()

        if routine_id is None:
            self.notify("No routine selected", severity="warning")
            return

        self._start_execution_worker(routine_id)

    @work(thread=True)
    def _start_execution_worker(self, routine_id: int) -> None:
        """Worker to start a new execution."""
        # Check if there are tasks
        tasks = self.db.get_tasks_by_routine(routine_id)
        if not tasks:
            self.call_from_thread(
                self.notify,
                "Add tasks first (press 't')",
                severity="warning",
            )
            return

        # Create new execution
        execution_id = self.db.create_execution(routine_id)
        self.call_from_thread(self._show_execution_view, execution_id)

    def _show_execution_view(self, execution_id: int) -> None:
        """Show the execution view."""
        self.push_screen(
            ExecutionView(
                execution_id=execution_id,
                db=self.db,
            ),
            self._handle_execution_closed,
        )

    def _handle_execution_closed(self, result) -> None:
        """Handle execution view closing - reload to update counts."""
        self.load_routines()

    def action_view_history(self) -> None:
        """View execution history for the selected routine."""
        if not self._on_main_screen() or not self._routine_table_focused():
            return
        table = self.query_one("#routine-table", RoutineTable)
        routine_id = table.get_selected_routine_id()

        if routine_id is None:
            self.notify("No routine selected", severity="warning")
            return

        self._load_routine_for_history(routine_id)

    @work(thread=True)
    def _load_routine_for_history(self, routine_id: int) -> None:
        """Load routine data for history view."""
        routine = self.db.get_routine(routine_id)
        if routine:
            self.call_from_thread(self._show_history_view, routine)
        else:
            self.call_from_thread(self.notify, "Routine not found", severity="error")

    def _show_history_view(self, routine: dict) -> None:
        """Show the history view for a routine."""
        self.push_screen(
            HistoryView(
                routine_id=routine["id"],
                routine_name=routine["name"],
                db=self.db,
            ),
            self._handle_history_closed,
        )

    def _handle_history_closed(self, result) -> None:
        """Handle history view closing - reload to update counts."""
        self.load_routines()
