"""FeedTable widget for displaying RSS feeds."""

from textual.widgets import DataTable

from organiser.apps.rss.models import Feed, format_date


class FeedTable(DataTable):
    """A table widget for displaying RSS feeds.

    This widget uses Textual's DataTable to display feeds in a formatted table
    with columns for ID, Title, URL, Last Fetched, and Item Count.
    """

    def on_mount(self) -> None:
        """Called when the widget is mounted."""
        # Add columns
        self.add_column("ID", key="id", width=6)
        self.add_column("Title", key="title", width=25)
        self.add_column("URL", key="url", width=35)
        self.add_column("Last Fetched", key="fetched", width=18)
        self.add_column("Items", key="items", width=8)

        # Enable cursor and zebra stripes
        self.cursor_type = "row"
        self.zebra_stripes = True

    def populate(self, feeds: list[Feed], item_counts: dict[int, int] = None) -> None:
        """Populate the table with feeds.

        Args:
            feeds: List of Feed objects to display
            item_counts: Optional dict mapping feed_id to item count
        """
        # Clear existing rows
        self.clear()

        item_counts = item_counts or {}

        # Add feeds to table
        for feed in feeds:
            # Get display values
            title = feed.display_title
            if len(title) > 25:
                title = title[:22] + "..."

            url = feed.url
            if len(url) > 35:
                url = url[:32] + "..."

            last_fetched = format_date(feed.last_fetched_at) if feed.last_fetched_at else "Never"
            item_count = str(item_counts.get(feed.id, 0))

            # Add row
            self.add_row(
                str(feed.id),
                title,
                url,
                last_fetched,
                item_count,
                key=str(feed.id)
            )
