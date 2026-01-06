"""Active executions table widget for displaying in-progress executions."""

from textual.widgets import DataTable


class ActiveExecutionsTable(DataTable):
    """DataTable for displaying active (in-progress) executions."""

    def on_mount(self) -> None:
        """Set up the table columns."""
        self.add_column("Routine", key="routine", width=25)
        self.add_column("Name", key="name", width=20)
        self.add_column("Progress", key="progress", width=12)
        self.add_column("Started", key="started", width=18)

        self.cursor_type = "row"
        self.zebra_stripes = True

    def populate(self, executions: list[dict]) -> None:
        """Populate the table with active executions.

        Args:
            executions: List of execution dicts with routine_name and progress_percent.
        """
        self.clear()

        for execution in executions:
            routine_name = execution.get("routine_name", "Unknown")
            if len(routine_name) > 23:
                routine_name = routine_name[:21] + "..."

            name = execution.get("name", "")
            if len(name) > 18:
                name = name[:16] + "..."

            progress = execution.get("progress_percent", 0)
            progress_str = f"{progress:.0f}%"

            # Format started date
            started = execution.get("started_at", "")
            if started:
                try:
                    from datetime import datetime
                    dt = datetime.fromisoformat(started)
                    started = dt.strftime("%Y-%m-%d %H:%M")
                except (ValueError, TypeError):
                    pass

            self.add_row(
                routine_name,
                name,
                progress_str,
                started,
                key=str(execution["id"]),
            )

    def get_selected_execution_id(self) -> int | None:
        """Get the ID of the currently selected execution.

        Returns:
            The execution ID, or None if no selection.
        """
        if self.row_count == 0:
            return None

        try:
            row_key, _ = self.coordinate_to_cell_key(self.cursor_coordinate)
            return int(row_key.value)
        except Exception:
            return None
