"""RSS Reader application - main app class."""

import webbrowser
from pathlib import Path
from typing import Optional

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.css.query import NoMatches
from textual.screen import ModalScreen
from textual.widgets import Footer, Header, Label, Static

from organiser.apps.rss.database import RSSDatabase
from organiser.apps.rss.models import Feed, FeedItem
from organiser.apps.rss.parser import FeedParser
from organiser.apps.rss.widgets.confirm_delete import ConfirmDelete
from organiser.apps.rss.widgets.feed_details import FeedDetails
from organiser.apps.rss.widgets.feed_form import FeedForm
from organiser.apps.rss.widgets.feed_table import FeedTable
from organiser.apps.rss.widgets.item_table import ItemTable


class ReaderScreen(ModalScreen[None]):
    """Modal screen for reading article content.

    Displays the full content of a feed item with the ability to open in browser.
    """

    BINDINGS = [
        Binding("o", "open_browser", "Open in Browser", priority=True),
        Binding("escape", "close", "Close", priority=True),
        Binding("q", "close", "Close", show=False),
    ]

    DEFAULT_CSS = """
    ReaderScreen {
        align: center middle;
    }

    ReaderScreen > VerticalScroll {
        width: 90%;
        height: 90%;
        border: thick $primary;
        background: $surface;
        padding: 1 2;
    }

    ReaderScreen #article-title {
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
    }

    ReaderScreen #article-meta {
        color: $text-muted;
        margin-bottom: 1;
    }

    ReaderScreen #article-content {
        margin-top: 1;
    }
    """

    def __init__(self, item: FeedItem):
        """Initialize the reader screen.

        Args:
            item: The feed item to display
        """
        super().__init__()
        self.item = item

    def compose(self) -> ComposeResult:
        """Compose the reader screen."""
        with VerticalScroll():
            yield Label(self.item.title, id="article-title")
            yield Label(self.item.display_date, id="article-meta")
            # Use content if available, fall back to description
            content = self.item.content or self.item.description or "No content available."
            # Strip HTML tags for basic display (simple approach)
            content = self._strip_html(content)
            yield Static(content, id="article-content")
        yield Footer()

    def _strip_html(self, html: str) -> str:
        """Strip HTML tags for plain text display.

        Args:
            html: HTML content

        Returns:
            str: Plain text content
        """
        import re
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', html)
        # Decode common HTML entities
        text = text.replace('&nbsp;', ' ')
        text = text.replace('&amp;', '&')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&quot;', '"')
        text = text.replace('&#39;', "'")
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        # Add paragraph breaks
        text = text.replace('. ', '.\n\n')
        return text.strip()

    def action_open_browser(self) -> None:
        """Open the article in browser."""
        webbrowser.open(self.item.link)

    def action_close(self) -> None:
        """Close the reader screen."""
        self.dismiss(None)


class ItemListScreen(ModalScreen[None]):
    """Modal screen for displaying feed items.

    Shows items from a selected feed and allows reading or opening in browser.
    """

    BINDINGS = [
        Binding("enter", "read_item", "Read", priority=True),
        Binding("o", "open_browser", "Browser", priority=True),
        Binding("escape", "close", "Close", priority=True),
        Binding("q", "close", "Close", show=False),
        Binding("j", "move_down", "Down", show=False),
        Binding("k", "move_up", "Up", show=False),
        Binding("g", "move_top", "Top", show=False),
        Binding("G", "move_bottom", "Bottom", show=False),
    ]

    DEFAULT_CSS = """
    ItemListScreen {
        align: center middle;
    }

    ItemListScreen > VerticalScroll {
        width: 90%;
        height: 80%;
        border: thick $primary;
        background: $surface;
    }

    ItemListScreen #header-label {
        padding: 1 2;
        background: $primary;
        color: $text;
        text-style: bold;
    }

    ItemListScreen #hint-label {
        padding: 0 2;
        color: $text-muted;
    }

    ItemListScreen ItemTable {
        height: 100%;
    }
    """

    def __init__(self, feed: Feed, items: list[FeedItem]):
        """Initialize the item list screen.

        Args:
            feed: The parent feed
            items: List of items to display
        """
        super().__init__()
        self.feed = feed
        self.items = items
        self._items_by_id: dict[int, FeedItem] = {item.id: item for item in items}

    def compose(self) -> ComposeResult:
        """Compose the item list screen."""
        with VerticalScroll():
            yield Label(f"Feed: {self.feed.display_title}", id="header-label")
            yield ItemTable(id="item-table")
        yield Footer()

    def on_mount(self) -> None:
        """Called when screen is mounted."""
        table = self.query_one(ItemTable)
        table.populate(self.items)
        table.focus()

    def _get_selected_item(self) -> Optional[FeedItem]:
        """Get the currently selected item."""
        table = self.query_one(ItemTable)
        if table.cursor_row < 0 or table.row_count == 0:
            return None
        cursor_row = table.cursor_row
        if cursor_row < len(self.items):
            return self.items[cursor_row]
        return None

    def action_read_item(self) -> None:
        """Open the selected item in reader."""
        item = self._get_selected_item()
        if item:
            self.app.push_screen(ReaderScreen(item))

    def action_open_browser(self) -> None:
        """Open the selected item in browser."""
        item = self._get_selected_item()
        if item:
            webbrowser.open(item.link)

    def action_close(self) -> None:
        """Close the item list screen."""
        self.dismiss(None)

    def action_move_down(self) -> None:
        """Move cursor down."""
        table = self.query_one(ItemTable)
        if table.row_count > 0:
            table.action_cursor_down()

    def action_move_up(self) -> None:
        """Move cursor up."""
        table = self.query_one(ItemTable)
        if table.row_count > 0:
            table.action_cursor_up()

    def action_move_top(self) -> None:
        """Move cursor to top."""
        table = self.query_one(ItemTable)
        if table.row_count > 0:
            table.move_cursor(row=0)

    def action_move_bottom(self) -> None:
        """Move cursor to bottom."""
        table = self.query_one(ItemTable)
        if table.row_count > 0:
            table.move_cursor(row=table.row_count - 1)


class RSSApp(App):
    """RSS Reader application.

    This is the main application class for the RSS reader app. It manages
    RSS feeds and allows viewing their items.

    Thread Safety:
    -------------
    This app uses Textual's @work decorator for database and network operations
    to avoid blocking the UI. The threading pattern is:

    1. Main thread captures widget state (e.g., load_feeds)
    2. Worker thread performs database/network I/O (e.g., _load_feeds_worker)
    3. Worker calls back to main thread via call_from_thread (e.g., display_feeds)

    IMPORTANT: Never access widgets from worker threads. Always capture values
    in the main thread first and pass them as parameters to worker methods.
    Use call_from_thread() to update the UI from worker threads.
    """

    # CSS file for styling
    CSS_PATH = Path(__file__).parent / "styles.tcss"

    # Keyboard bindings
    BINDINGS = [
        Binding("n", "new_feed", "New", priority=True),
        Binding("e", "edit_feed", "Edit", priority=True),
        Binding("d", "delete_feed", "Delete", priority=True),
        Binding("i", "feed_details", "Info", priority=True),
        Binding("v", "view_items", "View Items", priority=True),
        Binding("r", "refresh_feed", "Refresh", priority=True),
        Binding("R", "refresh_all", "Refresh All", priority=True),
        Binding("q", "quit", "Quit", priority=True),
        # Vim navigation bindings
        Binding("j", "move_down", "Down", show=False),
        Binding("k", "move_up", "Up", show=False),
        Binding("g", "move_top", "Top", show=False),
        Binding("G", "move_bottom", "Bottom", show=False),
    ]

    def __init__(self, db_path: str = "data/organiser.db"):
        """Initialize the RSS app.

        Args:
            db_path: Path to the SQLite database file
        """
        super().__init__()
        self.db_path = db_path
        self.db = RSSDatabase(db_path)
        self._item_counts: dict[int, int] = {}

    def compose(self) -> ComposeResult:
        """Build the RSS app UI.

        Yields:
            Widget: UI components
        """
        yield Header()
        yield FeedTable(id="feed-table")
        yield Footer()

    def on_mount(self) -> None:
        """Called when the app is mounted."""
        self.title = "Organiser - RSS Reader"
        self.sub_title = "Manage your feeds"

        self.load_feeds()

        # Set focus on the table so keyboard shortcuts work immediately
        table = self.query_one(FeedTable)
        table.focus()

    @on(FeedTable.RowSelected)
    def on_feed_selected(self, event: FeedTable.RowSelected) -> None:
        """Handle Enter key on a feed row - view items."""
        self.action_view_items()

    def load_feeds(self) -> None:
        """Load feeds from database in background thread."""
        self._load_feeds_worker()

    @work(thread=True)
    def _load_feeds_worker(self) -> None:
        """Worker method that runs in background thread."""
        try:
            # Query database (no widget access - thread safe)
            feeds_data = self.db.get_all()
            feeds = [Feed.from_dict(data) for data in feeds_data]

            # Get item counts for each feed
            item_counts = {}
            for feed in feeds:
                item_counts[feed.id] = self.db.get_item_count(feed.id)

            self.call_from_thread(self.display_feeds, feeds, item_counts)
        except Exception as e:
            self.call_from_thread(
                self.notify,
                f"Failed to load feeds: {e}",
                severity="error"
            )
            self.call_from_thread(self.display_feeds, [], {})

    def display_feeds(self, feeds: list[Feed], item_counts: dict[int, int]) -> None:
        """Update the UI with feeds (runs in main thread).

        Args:
            feeds: List of Feed objects to display
            item_counts: Dictionary mapping feed ID to item count
        """
        self._item_counts = item_counts
        table = self.query_one(FeedTable)
        table.populate(feeds, item_counts)

        # Update subtitle
        count = len(feeds)
        self.sub_title = f"{count} feed{'s' if count != 1 else ''}"

    def _on_main_screen(self) -> bool:
        """Check if we're on the main screen (no modals open)."""
        return len(self.screen_stack) == 1

    def action_new_feed(self) -> None:
        """Show the form to create a new feed."""
        if not self._on_main_screen():
            return
        self.push_screen(FeedForm(title="Add New Feed"), self.handle_feed_created)

    def action_edit_feed(self) -> None:
        """Show the form to edit the selected feed."""
        if not self._on_main_screen():
            return
        table = self.query_one(FeedTable)

        if table.cursor_row < 0 or table.row_count == 0:
            self.notify("No feed selected", severity="warning")
            return

        row_key = table.get_row_at(table.cursor_row)
        feed_id = int(row_key[0])

        feed_data = self.db.find(feed_id)
        if not feed_data:
            self.notify("Feed not found", severity="error")
            return

        self.push_screen(
            FeedForm(title="Edit Feed", feed_data=feed_data),
            self.handle_feed_updated
        )

    def action_delete_feed(self) -> None:
        """Delete the selected feed with confirmation."""
        if not self._on_main_screen():
            return
        table = self.query_one(FeedTable)

        if table.cursor_row < 0 or table.row_count == 0:
            self.notify("No feed selected", severity="warning")
            return

        row_key = table.get_row_at(table.cursor_row)
        feed_id = int(row_key[0])

        feed_data = self.db.find(feed_id)
        if not feed_data:
            self.notify("Feed not found", severity="error")
            return

        item_count = self._item_counts.get(feed_id, 0)

        def handle_confirm(confirmed: bool) -> None:
            if confirmed:
                self.delete_feed(feed_id)

        self.push_screen(
            ConfirmDelete(feed_data.get("title") or feed_data["url"], item_count),
            handle_confirm
        )

    def action_feed_details(self) -> None:
        """Show details for the selected feed."""
        if not self._on_main_screen():
            return
        table = self.query_one(FeedTable)

        if table.cursor_row < 0 or table.row_count == 0:
            self.notify("No feed selected", severity="warning")
            return

        row_key = table.get_row_at(table.cursor_row)
        feed_id = int(row_key[0])

        feed_data = self.db.find(feed_id)
        if not feed_data:
            self.notify("Feed not found", severity="error")
            return

        feed = Feed.from_dict(feed_data)
        item_count = self._item_counts.get(feed_id, 0)

        self.push_screen(FeedDetails(feed, item_count))

    def action_view_items(self) -> None:
        """View items for the selected feed."""
        if not self._on_main_screen():
            return
        table = self.query_one(FeedTable)

        if table.cursor_row < 0 or table.row_count == 0:
            self.notify("No feed selected", severity="warning")
            return

        row_key = table.get_row_at(table.cursor_row)
        feed_id = int(row_key[0])

        # Load items and show screen
        self._view_items_worker(feed_id)

    @work(thread=True)
    def _view_items_worker(self, feed_id: int) -> None:
        """Load items for a feed in background thread."""
        try:
            feed_data = self.db.find(feed_id)
            if not feed_data:
                self.call_from_thread(self.notify, "Feed not found", severity="error")
                return

            feed = Feed.from_dict(feed_data)
            items_data = self.db.get_items_by_feed(feed_id)
            items = [FeedItem.from_dict(data) for data in items_data]

            if not items:
                self.call_from_thread(
                    self.notify,
                    "No items. Press 'r' to refresh the feed.",
                    severity="information"
                )
                return

            self.call_from_thread(self._show_items_screen, feed, items)
        except Exception as e:
            self.call_from_thread(self.notify, f"Failed to load items: {e}", severity="error")

    def _show_items_screen(self, feed: Feed, items: list[FeedItem]) -> None:
        """Show the items screen (runs in main thread)."""
        self.push_screen(ItemListScreen(feed, items))

    def action_refresh_feed(self) -> None:
        """Refresh the selected feed."""
        if not self._on_main_screen():
            return
        table = self.query_one(FeedTable)

        if table.cursor_row < 0 or table.row_count == 0:
            self.notify("No feed selected", severity="warning")
            return

        row_key = table.get_row_at(table.cursor_row)
        feed_id = int(row_key[0])

        self.notify("Refreshing feed...", severity="information")
        self._refresh_feed_worker(feed_id)

    def action_refresh_all(self) -> None:
        """Refresh all feeds."""
        if not self._on_main_screen():
            return
        feeds_data = self.db.get_all()
        if not feeds_data:
            self.notify("No feeds to refresh", severity="warning")
            return

        self.notify(f"Refreshing {len(feeds_data)} feeds...", severity="information")
        for feed_data in feeds_data:
            self._refresh_feed_worker(feed_data["id"])

    @work(thread=True)
    def _refresh_feed_worker(self, feed_id: int) -> None:
        """Refresh a feed in background thread."""
        try:
            feed_data = self.db.find(feed_id)
            if not feed_data:
                return

            # Fetch the feed
            success, feed_content, error = FeedParser.fetch_feed(feed_data["url"])

            if not success:
                self.call_from_thread(
                    self.notify,
                    f"Failed to fetch feed: {error}",
                    severity="error"
                )
                return

            # Update feed metadata
            from datetime import datetime
            self.db.update(
                feed_id,
                title=feed_content["title"] or feed_data.get("title"),
                description=feed_content.get("description"),
                last_fetched_at=datetime.now().isoformat()
            )

            # Add new items
            new_count = 0
            for item in feed_content["items"]:
                result = self.db.create_item(
                    feed_id=feed_id,
                    title=item["title"],
                    link=item["link"],
                    guid=item["guid"],
                    description=item.get("description"),
                    content=item.get("content"),
                    published_at=item.get("published_at")
                )
                if result:
                    new_count += 1

            # Reload feeds display
            self.call_from_thread(self.load_feeds)

            if new_count > 0:
                self.call_from_thread(
                    self.notify,
                    f"Added {new_count} new item{'s' if new_count != 1 else ''}",
                    severity="information"
                )
        except Exception as e:
            self.call_from_thread(self.notify, f"Refresh failed: {e}", severity="error")

    @work(thread=True)
    def handle_feed_created(self, result: Optional[dict]) -> None:
        """Handle new feed creation result.

        Args:
            result: Form result dict or None if cancelled
        """
        if result is None:
            return

        try:
            # Check if URL already exists
            existing_feeds = self.db.get_all()
            for feed in existing_feeds:
                if feed["url"] == result["url"]:
                    self.call_from_thread(
                        self.notify,
                        "A feed with this URL already exists",
                        severity="error"
                    )
                    return

            # Create the feed in the database
            feed_id = self.db.create(
                url=result["url"],
                title=result.get("title")
            )

            self.call_from_thread(self.notify, "Feed added successfully", severity="information")
            self.call_from_thread(self.load_feeds)

            # Auto-refresh the new feed
            self._refresh_feed_worker(feed_id)
        except Exception as e:
            self.call_from_thread(self.notify, f"Failed to add feed: {e}", severity="error")

    @work(thread=True)
    def handle_feed_updated(self, result: Optional[dict]) -> None:
        """Handle feed update result.

        Args:
            result: Form result dict or None if cancelled
        """
        if result is None:
            return

        try:
            self.db.update(
                feed_id=result["id"],
                url=result["url"],
                title=result.get("title")
            )

            self.call_from_thread(self.notify, "Feed updated successfully", severity="information")
            self.call_from_thread(self.load_feeds)
        except Exception as e:
            self.call_from_thread(self.notify, f"Failed to update feed: {e}", severity="error")

    @work(thread=True)
    def delete_feed(self, feed_id: int) -> None:
        """Delete a feed from the database.

        Args:
            feed_id: ID of the feed to delete
        """
        try:
            self.db.destroy(feed_id)
            self.call_from_thread(self.notify, "Feed deleted successfully", severity="information")
            self.call_from_thread(self.load_feeds)
        except Exception as e:
            self.call_from_thread(self.notify, f"Failed to delete feed: {e}", severity="error")

    def action_move_down(self) -> None:
        """Move cursor down in the table (vim j key)."""
        try:
            table = self.query_one(FeedTable)
            if table.row_count > 0:
                table.action_cursor_down()
        except NoMatches:
            pass

    def action_move_up(self) -> None:
        """Move cursor up in the table (vim k key)."""
        try:
            table = self.query_one(FeedTable)
            if table.row_count > 0:
                table.action_cursor_up()
        except NoMatches:
            pass

    def action_move_top(self) -> None:
        """Move cursor to top of table (vim g key)."""
        try:
            table = self.query_one(FeedTable)
            if table.row_count > 0:
                table.move_cursor(row=0)
        except NoMatches:
            pass

    def action_move_bottom(self) -> None:
        """Move cursor to bottom of table (vim G key)."""
        try:
            table = self.query_one(FeedTable)
            if table.row_count > 0:
                table.move_cursor(row=table.row_count - 1)
        except NoMatches:
            pass


if __name__ == "__main__":
    app = RSSApp()
    app.run()
