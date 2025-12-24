"""ItemTable widget for displaying RSS feed items."""

from textual.widgets import DataTable

from organiser.apps.rss.models import FeedItem


class ItemTable(DataTable):
    """A table widget for displaying RSS feed items.

    This widget uses Textual's DataTable to display feed items in a formatted table
    with columns for Title, Published Date, and Link.
    """

    def on_mount(self) -> None:
        """Called when the widget is mounted."""
        # Add columns with max widths to prevent horizontal scrolling
        self.add_column("Title", key="title", width=100)
        self.add_column("Published", key="published", width=18)

        # Enable cursor and zebra stripes
        self.cursor_type = "row"
        self.zebra_stripes = True

    def populate(self, items: list[FeedItem]) -> None:
        """Populate the table with feed items.

        Args:
            items: List of FeedItem objects to display
        """
        # Clear existing rows
        self.clear()

        # Add items to table
        for item in items:
            title = item.title

            # Add saved indicator
            if item.is_saved:
                title = "[S] " + title

            # Truncate title to fit column width
            if len(title) > 97:
                title = title[:94] + "..."

            # Add row with item ID as key
            self.add_row(
                title,
                item.display_date,
                key=str(item.id)
            )
