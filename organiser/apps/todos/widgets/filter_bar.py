"""Filter bar widget for searching and filtering todos."""

import asyncio

from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.reactive import reactive
from textual.widgets import Input, Label, Select

from organiser.apps.todos.models import format_status


class FilterBar(Vertical):
    """Filter bar for searching and filtering todos.

    This widget provides:
    - Search input for filtering by ID, title, or description
    - Status filter dropdown (all, pending, in_progress, completed)
    - Sort order dropdown (smart, newest, oldest, updated, alpha)
    """

    # Debounce delay for search input (seconds)
    SEARCH_DEBOUNCE_SECONDS = 0.3

    class Changed(Message):
        """Message sent when any filter changes."""
        pass

    # Reactive properties that trigger updates when changed
    # Namespaced with filter_ to avoid collisions with Widget internals
    filter_search_query: reactive[str] = reactive("", init=False)
    filter_status: reactive[str] = reactive("all", init=False)
    filter_sort_order: reactive[str] = reactive("smart", init=False)

    def __init__(self, **kwargs) -> None:
        """Initialize the FilterBar widget."""
        super().__init__(**kwargs)
        self._suppressing_events = False

    DEFAULT_CSS = """
    FilterBar {
        height: auto;
        padding: 1;
        background: $surface;
        border: solid $primary;
    }

    FilterBar .search-row {
        width: 100%;
        height: auto;
        margin-bottom: 1;
    }

    FilterBar .filters-row {
        width: 100%;
        height: auto;
    }

    FilterBar Label {
        width: auto;
        padding: 0 1;
        content-align: center middle;
        text-style: bold;
    }

    FilterBar Input {
        width: 100%;
        border: tall $accent;
        background: $panel;
    }

    FilterBar Input:focus {
        border: tall $accent 50%;
        background: $panel;
    }

    FilterBar Input > .input--placeholder {
        color: $text-muted;
        text-style: italic;
    }

    FilterBar Select {
        width: auto;
        min-width: 20;
        margin: 0 1;
    }
    """

    def compose(self) -> ComposeResult:
        """Compose the filter bar widgets."""
        # Search bar on top (full width)
        with Horizontal(classes="search-row"):
            yield Label("Search:")
            yield Input(
                placeholder="Search by ID, title, or description...",
                id="search_input"
            )

        # Filter dropdowns on bottom row
        with Horizontal(classes="filters-row"):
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
        # Exit early if events are suppressed (e.g., during clear_filters)
        if self._suppressing_events:
            return

        if event.input.id == "search_input":
            self.filter_search_query = event.value
            # Debounce search to avoid excessive queries while typing
            self._post_changed_debounced()

    @work(exclusive=True)
    async def _post_changed_debounced(self) -> None:
        """Post changed message after debounce delay.

        Uses exclusive=True to cancel previous calls if new input arrives.
        This prevents excessive database queries while the user is typing.
        """
        await asyncio.sleep(self.SEARCH_DEBOUNCE_SECONDS)
        self.post_message(self.Changed())

    def on_select_changed(self, event: Select.Changed) -> None:
        """Handle select dropdown changes.

        Args:
            event: Select changed event
        """
        if self._suppressing_events:
            return

        if event.select.id == "status_select":
            self.filter_status = str(event.value)
            self.post_message(self.Changed())
        elif event.select.id == "sort_select":
            self.filter_sort_order = str(event.value)
            self.post_message(self.Changed())

    def clear_filters(self) -> None:
        """Clear all filters and reset to defaults.

        Updates reactive properties directly and syncs widgets, then posts
        a single Changed message to avoid redundant database queries.
        """
        self._suppressing_events = True
        try:
            # Update reactive properties first
            self.filter_search_query = ""
            self.filter_status = "all"
            self.filter_sort_order = "smart"

            # Sync widget values to match reactive properties
            # This is done after setting reactive props to ensure consistency
            search_input = self.query_one("#search_input", Input)
            search_input.value = ""

            status_select = self.query_one("#status_select", Select)
            status_select.value = "all"

            sort_select = self.query_one("#sort_select", Select)
            sort_select.value = "smart"
        except Exception as e:
            # Log any widget access errors but don't crash
            self.log.error(f"Error clearing filters: {e}")
        finally:
            self._suppressing_events = False

        # Post Changed message after current event loop iteration completes
        # This ensures all widget updates are fully processed first
        self.call_later(self.post_message, self.Changed())

    def get_active_filters_summary(self) -> str:
        """Get a summary of active filters.

        Returns:
            String describing active filters, or empty if none
        """
        filters = []

        if self.filter_search_query:
            filters.append(f"Search: '{self.filter_search_query}'")

        if self.filter_status != "all":
            filters.append(f"Status: {format_status(self.filter_status)}")

        if self.filter_sort_order != "smart":
            filters.append(f"Sort: {self.filter_sort_order.title()}")

        return " | ".join(filters) if filters else "No filters active"

    def focus_search(self) -> None:
        """Focus on the search input box.

        Called when user presses 's' hotkey.
        """
        search_input = self.query_one("#search_input", Input)
        search_input.focus()

    def cycle_status(self) -> None:
        """Cycle through status filter options.

        Cycles through: all -> pending -> in_progress -> completed -> all
        """
        status_select = self.query_one("#status_select", Select)
        status_options = ["all", "pending", "in_progress", "completed"]

        current_status = str(status_select.value)
        current_index = status_options.index(current_status) if current_status in status_options else 0
        next_index = (current_index + 1) % len(status_options)

        status_select.value = status_options[next_index]

    @on(Input.Submitted, "#search_input")
    def on_search_submitted(self, event: Input.Submitted) -> None:
        """Handle Enter key in search box.

        Returns focus to the todo table when user presses Enter.
        """
        # Return focus to the table (direct call - programming error if missing)
        self.app.return_focus_to_table()  # type: ignore[attr-defined]
