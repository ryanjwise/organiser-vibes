"""Routine table widget for displaying routines list."""

from textual.widgets import DataTable

from organiser.apps.routines.models import Routine


class RoutineTable(DataTable):
    """DataTable for displaying routines with stats."""

    def on_mount(self) -> None:
        """Set up the table columns."""
        self.add_column("", key="favorite", width=3)  # Star icon
        self.add_column("Name", key="name", width=30)
        self.add_column("Tasks", key="tasks", width=8)
        self.add_column("Active", key="active", width=8)
        self.add_column("Description", key="description", width=40)

        self.cursor_type = "row"
        self.zebra_stripes = True

    def populate(self, routines: list[dict]) -> None:
        """Populate the table with routines.

        Args:
            routines: List of routine dicts with task_count and active_execution_count.
        """
        self.clear()

        for routine in routines:
            favorite_icon = "★" if routine.get("is_favorite") else ""
            name = routine["name"][:28] + "…" if len(routine["name"]) > 29 else routine["name"]
            task_count = str(routine.get("task_count", 0))
            active_count = str(routine.get("active_execution_count", 0))
            description = routine.get("description") or ""
            if len(description) > 38:
                description = description[:36] + "…"

            self.add_row(
                favorite_icon,
                name,
                task_count,
                active_count,
                description,
                key=str(routine["id"]),
            )

    def get_selected_routine_id(self) -> int | None:
        """Get the ID of the currently selected routine.

        Returns:
            The routine ID, or None if no selection.
        """
        if self.row_count == 0:
            return None

        try:
            row_key, _ = self.coordinate_to_cell_key(self.cursor_coordinate)
            return int(row_key.value)
        except Exception:
            return None
