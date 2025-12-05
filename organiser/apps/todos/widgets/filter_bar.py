"""Filter bar widget for searching and filtering todos."""

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.reactive import reactive
from textual.widgets import Input, Label, Select


class FilterBar(Horizontal):
    """Filter bar for searching and filtering todos.

    This widget provides:
    - Search input for filtering by ID, title, or description
    - Status filter dropdown (all, pending, in_progress, completed)
    - Sort order dropdown (smart, newest, oldest, updated, alpha)
    """

    # Reactive properties that trigger updates when changed
    search_query: reactive[str] = reactive("", init=False)
    status_filter: reactive[str] = reactive("all", init=False)
    sort_order: reactive[str] = reactive("smart", init=False)

    DEFAULT_CSS = """
    FilterBar {
        height: auto;
        padding: 1;
        background: $surface;
        border: solid $primary;
    }

    FilterBar Label {
        width: auto;
        padding: 0 1;
        content-align: center middle;
    }

    FilterBar Input {
        width: 1fr;
        margin: 0 1;
    }

    FilterBar Select {
        width: auto;
        min-width: 20;
        margin: 0 1;
    }
    """

    def compose(self) -> ComposeResult:
        """Compose the filter bar widgets."""
        yield Label("Search:")
        yield Input(
            placeholder="Search by ID, title, or description...",
            id="search_input"
        )
        yield Label("Status:")
        yield Select(
            options=[
                ("All", "all"),
                ("Pending", "pending"),
                ("In Progress", "in_progress"),
                ("Completed", "completed"),
            ],
            value="all",
            id="status_select"
        )
        yield Label("Sort:")
        yield Select(
            options=[
                ("Smart", "smart"),
                ("Newest", "newest"),
                ("Oldest", "oldest"),
                ("Updated", "updated"),
                ("Alphabetical", "alpha"),
            ],
            value="smart",
            id="sort_select"
        )

    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle search input changes.

        Args:
            event: Input changed event
        """
        if event.input.id == "search_input":
            self.search_query = event.value

    def on_select_changed(self, event: Select.Changed) -> None:
        """Handle select dropdown changes.

        Args:
            event: Select changed event
        """
        if event.select.id == "status_select":
            self.status_filter = str(event.value)
        elif event.select.id == "sort_select":
            self.sort_order = str(event.value)

    def clear_filters(self) -> None:
        """Clear all filters and reset to defaults."""
        # Clear search input
        search_input = self.query_one("#search_input", Input)
        search_input.value = ""

        # Reset status filter
        status_select = self.query_one("#status_select", Select)
        status_select.value = "all"

        # Reset sort order
        sort_select = self.query_one("#sort_select", Select)
        sort_select.value = "smart"

        # Update reactive properties (triggers watchers in parent)
        self.search_query = ""
        self.status_filter = "all"
        self.sort_order = "smart"

    def get_active_filters_summary(self) -> str:
        """Get a summary of active filters.

        Returns:
            String describing active filters, or empty if none
        """
        filters = []

        if self.search_query:
            filters.append(f"Search: '{self.search_query}'")

        if self.status_filter != "all":
            filters.append(f"Status: {self.status_filter.replace('_', ' ').title()}")

        if self.sort_order != "smart":
            filters.append(f"Sort: {self.sort_order.title()}")

        return " | ".join(filters) if filters else "No filters active"
