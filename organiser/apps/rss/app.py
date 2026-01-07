"""RSS Reader application - main app class."""

import webbrowser
from pathlib import Path
from typing import Optional

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.css.query import NoMatches
from textual.message import Message
from textual.screen import ModalScreen
from textual.widgets import Footer, Header, Label, Static

from organiser.apps.rss.database import RSSDatabase
from organiser.apps.rss.models import Feed, FeedItem
from organiser.apps.rss.parser import FeedParser
from organiser.core.widgets import ConfirmDelete
from organiser.apps.rss.widgets.feed_details import FeedDetails
from organiser.apps.rss.widgets.feed_form import FeedForm
from organiser.apps.rss.widgets.feed_table import FeedTable
from organiser.apps.rss.widgets.item_table import ItemTable
from organiser.apps.rss.widgets.save_note import SaveNoteModal


class ReaderScreen(ModalScreen[None]):
    """Modal screen for reading article content.

    Displays the full content of a feed item with the ability to open in browser.
    """

    BINDINGS = [
        Binding("o", "open_browser", "Open in Browser", priority=True),
        Binding("b", "save_item", "Bookmark", priority=True),
        Binding("escape", "close", "Close", priority=True),
        Binding("q", "close", "Close", show=False),
    ]

    DEFAULT_CSS = """
    ReaderScreen {
        align: center middle;
    }

    ReaderScreen > VerticalScroll {
        width: 95%;
        min-width: 80;
        max-width: 120;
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

    def __init__(self, item: FeedItem, db: Optional[RSSDatabase] = None):
        """Initialize the reader screen.

        Args:
            item: The feed item to display
            db: Database instance for saving (optional)
        """
        super().__init__()
        self.item = item
        self.db = db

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

    def action_save_item(self) -> None:
        """Save the current item with an optional note."""
        if not self.db:
            self.notify("Cannot save from this context", severity="warning")
            return

        if self.item.is_saved:
            self.notify("Item is already saved", severity="information")
            return

        item = self.item
        db = self.db

        def handle_save(note: Optional[str]) -> None:
            if note is not None:  # None means cancelled
                db.save_item(item.id, note if note else None)
                item.saved_at = "now"
                item.note = note if note else None
                self.notify("Item saved", severity="information")

        self.app.push_screen(SaveNoteModal(item.title), handle_save)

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
        Binding("b", "save_item", "Bookmark", priority=True),
        Binding("a", "toggle_viewed", "Show All", priority=True),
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
        width: 95%;
        min-width: 80;
        max-width: 150;
        height: 85%;
        border: thick $primary;
        background: $surface;
    }

    ItemListScreen #header-label {
        padding: 1 2;
        background: $primary;
        color: $text;
        text-style: bold;
    }

    ItemListScreen #filter-label {
        padding: 0 2;
        color: $text-muted;
    }

    ItemListScreen ItemTable {
        height: 100%;
        width: 100%;
    }
    """

    def __init__(self, feed: Feed, all_items: list[FeedItem], db: RSSDatabase):
        """Initialize the item list screen.

        Args:
            feed: The parent feed
            all_items: List of all items for this feed
            db: Database instance for marking viewed/saved
        """
        super().__init__()
        self.feed = feed
        self.all_items = all_items
        self.db = db
        self.show_viewed = False
        self._update_displayed_items()

    def _update_displayed_items(self) -> None:
        """Update the list of items to display based on filter."""
        if self.show_viewed:
            self.items = self.all_items
        else:
            self.items = [item for item in self.all_items if not item.is_viewed]

    def compose(self) -> ComposeResult:
        """Compose the item list screen."""
        with VerticalScroll():
            yield Label(f"Feed: {self.feed.display_title}", id="header-label")
            yield Label("", id="filter-label")
            yield ItemTable(id="item-table")
        yield Footer()

    def on_mount(self) -> None:
        """Called when screen is mounted."""
        self._refresh_display()

    def _refresh_display(self) -> None:
        """Refresh the item display."""
        self._update_displayed_items()
        table = self.query_one(ItemTable)
        table.populate(self.items)
        table.focus()
        self._update_filter_label()

    def _update_filter_label(self) -> None:
        """Update the filter status label."""
        label = self.query_one("#filter-label", Label)
        total = len(self.all_items)
        unviewed = len([i for i in self.all_items if not i.is_viewed])
        if self.show_viewed:
            label.update(f"Showing all {total} items (press 'a' to hide viewed)")
        else:
            label.update(f"Showing {unviewed} unviewed of {total} (press 'a' to show all)")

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
        """Open the selected item in reader and mark as viewed."""
        item = self._get_selected_item()
        if item:
            # Mark as viewed
            if not item.is_viewed:
                self.db.mark_viewed(item.id)
                item.viewed_at = "now"  # Update local state
            self.app.push_screen(ReaderScreen(item, self.db))

    def action_open_browser(self) -> None:
        """Open the selected item in browser and mark as viewed."""
        item = self._get_selected_item()
        if item:
            # Mark as viewed
            if not item.is_viewed:
                self.db.mark_viewed(item.id)
                item.viewed_at = "now"
            webbrowser.open(item.link)

    def action_save_item(self) -> None:
        """Save the selected item with an optional note."""
        item = self._get_selected_item()
        if not item:
            return

        if item.is_saved:
            self.app.notify("Item is already saved", severity="information")
            return

        def handle_save(note: Optional[str]) -> None:
            if note is not None:  # None means cancelled
                self.db.save_item(item.id, note if note else None)
                item.saved_at = "now"
                item.note = note if note else None
                self.app.notify("Item saved", severity="information")
                self._refresh_display()

        self.app.push_screen(SaveNoteModal(item.title), handle_save)

    def action_toggle_viewed(self) -> None:
        """Toggle showing/hiding viewed items."""
        self.show_viewed = not self.show_viewed
        self._refresh_display()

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


class SavedItemsScreen(ModalScreen[None]):
    """Modal screen for displaying saved items across all feeds."""

    BINDINGS = [
        Binding("enter", "read_item", "Read", priority=True),
        Binding("o", "open_browser", "Browser", priority=True),
        Binding("e", "edit_note", "Edit Note", priority=True),
        Binding("u", "unsave_item", "Unsave", priority=True),
        Binding("escape", "close", "Close", priority=True),
        Binding("q", "close", "Close", show=False),
        Binding("j", "move_down", "Down", show=False),
        Binding("k", "move_up", "Up", show=False),
        Binding("g", "move_top", "Top", show=False),
        Binding("G", "move_bottom", "Bottom", show=False),
    ]

    DEFAULT_CSS = """
    SavedItemsScreen {
        align: center middle;
    }

    SavedItemsScreen > VerticalScroll {
        width: 95%;
        min-width: 80;
        max-width: 150;
        height: 85%;
        border: thick $primary;
        background: $surface;
    }

    SavedItemsScreen #header-label {
        padding: 1 2;
        background: $primary;
        color: $text;
        text-style: bold;
    }

    SavedItemsScreen #count-label {
        padding: 0 2;
        color: $text-muted;
    }

    SavedItemsScreen DataTable {
        height: 100%;
        width: 100%;
    }
    """

    def __init__(self, items: list[FeedItem], db: RSSDatabase):
        """Initialize the saved items screen.

        Args:
            items: List of saved items
            db: Database instance for operations
        """
        super().__init__()
        self.items = items
        self.db = db

    def compose(self) -> ComposeResult:
        """Compose the saved items screen."""
        from textual.widgets import DataTable
        with VerticalScroll():
            yield Label("Saved Items", id="header-label")
            yield Label(f"{len(self.items)} saved items", id="count-label")
            yield DataTable(id="saved-table")
        yield Footer()

    def on_mount(self) -> None:
        """Called when screen is mounted."""
        from textual.widgets import DataTable
        table = self.query_one("#saved-table", DataTable)
        # Set max widths to prevent horizontal scrolling
        table.add_column("Title", key="title", width=60)
        table.add_column("Feed", key="feed", width=20)
        table.add_column("Saved", key="saved", width=12)
        table.add_column("Note", key="note", width=30)
        table.cursor_type = "row"
        table.zebra_stripes = True
        self._populate_table()
        table.focus()

    def _populate_table(self) -> None:
        """Populate the table with saved items."""
        from textual.widgets import DataTable
        from organiser.apps.rss.models import format_date
        table = self.query_one("#saved-table", DataTable)
        table.clear()

        for item in self.items:
            # Truncate to fit column widths
            title = item.title
            if len(title) > 57:
                title = title[:54] + "..."

            feed = item.feed_title or "Unknown"
            if len(feed) > 17:
                feed = feed[:14] + "..."

            # Format saved date (just the date part)
            saved_date = ""
            if item.saved_at:
                formatted = format_date(item.saved_at)
                if formatted != "Unknown":
                    saved_date = formatted[:10]  # Just YYYY-MM-DD

            note = item.note or ""
            if len(note) > 27:
                note = note[:24] + "..."

            table.add_row(title, feed, saved_date, note, key=str(item.id))

        # Update count
        label = self.query_one("#count-label", Label)
        label.update(f"{len(self.items)} saved items")

    def _get_selected_item(self) -> Optional[FeedItem]:
        """Get the currently selected item."""
        from textual.widgets import DataTable
        table = self.query_one("#saved-table", DataTable)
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
            self.app.push_screen(ReaderScreen(item, self.db))

    def action_open_browser(self) -> None:
        """Open the selected item in browser."""
        item = self._get_selected_item()
        if item:
            webbrowser.open(item.link)

    def action_edit_note(self) -> None:
        """Edit the note for the selected item."""
        item = self._get_selected_item()
        if not item:
            return

        def handle_edit(note: Optional[str]) -> None:
            if note is not None:  # None means cancelled
                self.db.update_note(item.id, note if note else None)
                item.note = note if note else None
                self.app.notify("Note updated", severity="information")
                self._populate_table()

        self.app.push_screen(
            SaveNoteModal(item.title, existing_note=item.note, edit_mode=True),
            handle_edit
        )

    def action_unsave_item(self) -> None:
        """Remove the saved status from the selected item."""
        item = self._get_selected_item()
        if not item:
            return

        self.db.unsave_item(item.id)
        self.items.remove(item)
        self.app.notify("Item unsaved", severity="information")
        self._populate_table()

    def action_close(self) -> None:
        """Close the saved items screen."""
        self.dismiss(None)

    def action_move_down(self) -> None:
        """Move cursor down."""
        from textual.widgets import DataTable
        table = self.query_one("#saved-table", DataTable)
        if table.row_count > 0:
            table.action_cursor_down()

    def action_move_up(self) -> None:
        """Move cursor up."""
        from textual.widgets import DataTable
        table = self.query_one("#saved-table", DataTable)
        if table.row_count > 0:
            table.action_cursor_up()

    def action_move_top(self) -> None:
        """Move cursor to top."""
        from textual.widgets import DataTable
        table = self.query_one("#saved-table", DataTable)
        if table.row_count > 0:
            table.move_cursor(row=0)

    def action_move_bottom(self) -> None:
        """Move cursor to bottom."""
        from textual.widgets import DataTable
        table = self.query_one("#saved-table", DataTable)
        if table.row_count > 0:
            table.move_cursor(row=table.row_count - 1)


class RSSApp(App):
    """RSS Reader application.

    This is the main application class for the RSS reader app. It manages
    RSS feeds and allows viewing their items.

    Thread Safety:
    -------------
    This app uses Textual's @work decorator for database and network operations
    to avoid blocking the UI. The threading pattern uses message passing for
    thread-safe DataTable updates:

    1. Main thread captures widget state and starts worker (load_feeds)
    2. Worker thread performs database/network I/O (_load_feeds_worker)
    3. Worker posts a message with data (post_message(FeedsLoaded(...)))
    4. Message handler runs on main thread and updates UI (@on(FeedsLoaded))

    IMPORTANT: Never manipulate DataTable from background threads - this causes
    SEGV crashes. Always use the message passing pattern for DataTable updates.
    """

    # Custom message for thread-safe data passing
    class FeedsLoaded(Message):
        """Message sent when feeds are loaded from database."""

        def __init__(self, feeds: list["Feed"], item_counts: dict[int, int], generation: int) -> None:
            self.feeds = feeds
            self.item_counts = item_counts
            self.generation = generation
            super().__init__()

    # CSS file for styling
    CSS_PATH = Path(__file__).parent / "styles.tcss"

    # Keyboard bindings
    # Note: Do NOT use priority=True here - it prevents modal screens from capturing input
    BINDINGS = [
        Binding("n", "new_feed", "New"),
        Binding("e", "edit_feed", "Edit"),
        Binding("d", "delete_feed", "Delete"),
        Binding("i", "feed_details", "Info"),
        Binding("v", "view_items", "View Items"),
        Binding("s", "saved_items", "Saved"),
        Binding("r", "refresh_feed", "Refresh"),
        Binding("R", "refresh_all", "Refresh All"),
        Binding("q", "quit", "Quit"),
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
        self._load_worker = None  # Track current worker for cancellation
        self._load_generation = 0  # Counter to prevent stale updates
        self._refresh_worker = None  # Track refresh worker to prevent concurrent refreshes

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

        # Cleanup old items on startup
        deleted = self.db.cleanup_old_items(days=7)
        if deleted > 0:
            self.notify(f"Cleaned up {deleted} old item{'s' if deleted != 1 else ''}", severity="information")

        self.load_feeds()

        # Set focus on the table so keyboard shortcuts work immediately
        table = self.query_one(FeedTable)
        table.focus()

    @on(FeedTable.RowSelected)
    def on_feed_selected(self, event: FeedTable.RowSelected) -> None:
        """Handle Enter key on a feed row - view items."""
        self.action_view_items()

    def load_feeds(self) -> None:
        """Load feeds from database in background thread.

        Uses worker cancellation and generation counter to prevent race conditions
        from overlapping loads.
        """
        # Cancel any existing worker to prevent race conditions
        if self._load_worker is not None and self._load_worker.is_running:
            self._load_worker.cancel()

        # Increment generation to invalidate any in-flight messages
        self._load_generation += 1
        self._load_worker = self._load_feeds_worker(self._load_generation)

    @work(thread=True)
    def _load_feeds_worker(self, generation: int) -> None:
        """Worker method that runs in background thread.

        Uses message passing for thread-safe DataTable updates.

        Args:
            generation: The load generation, used to discard stale updates.
        """
        try:
            # Query database (no widget access - thread safe)
            feeds_data = self.db.get_all()
            feeds = [Feed.from_dict(data) for data in feeds_data]

            # Get item counts for each feed
            item_counts = {}
            for feed in feeds:
                item_counts[feed.id] = self.db.get_item_count(feed.id)

            # Post message instead of calling UI methods directly
            self.post_message(self.FeedsLoaded(feeds, item_counts, generation))
        except Exception as e:
            # Notify user of database errors (notify is safe via call_from_thread)
            self.call_from_thread(
                self.notify,
                f"Failed to load feeds: {e}",
                severity="error"
            )
            # Post empty data to clear potentially stale data
            self.post_message(self.FeedsLoaded([], {}, generation))

    @on(FeedsLoaded)
    def _handle_feeds_loaded(self, event: FeedsLoaded) -> None:
        """Handle loaded feeds data on the main thread.

        This ensures all DataTable updates happen on the main thread,
        preventing SEGV crashes from thread-unsafe operations.

        Uses generation counter to discard stale updates from cancelled workers.
        """
        # Discard stale updates from cancelled workers
        if event.generation != self._load_generation:
            return

        self.display_feeds(event.feeds, event.item_counts)

    def display_feeds(self, feeds: list[Feed], item_counts: dict[int, int]) -> None:
        """Update the UI with feeds (runs on main thread only).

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
        warning = f"This will also delete {item_count} item(s)." if item_count > 0 else None

        def handle_confirm(confirmed: bool) -> None:
            if confirmed:
                self.delete_feed(feed_id)

        self.push_screen(
            ConfirmDelete(
                item_name=feed_data.get("title") or feed_data["url"],
                item_type="feed",
                warning=warning
            ),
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

    def action_saved_items(self) -> None:
        """View all saved items across feeds."""
        if not self._on_main_screen():
            return
        self._load_saved_items_worker()

    @work(thread=True)
    def _load_saved_items_worker(self) -> None:
        """Load saved items in background thread."""
        try:
            items_data = self.db.get_saved_items()
            if not items_data:
                self.call_from_thread(
                    self.notify,
                    "No saved items",
                    severity="information"
                )
                return

            items = [FeedItem.from_dict(data) for data in items_data]
            self.call_from_thread(self._show_saved_items_screen, items)
        except Exception as e:
            self.call_from_thread(self.notify, f"Failed to load saved items: {e}", severity="error")

    def _show_saved_items_screen(self, items: list[FeedItem]) -> None:
        """Show the saved items screen (runs in main thread)."""
        self.push_screen(SavedItemsScreen(items, self.db))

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
        self.push_screen(ItemListScreen(feed, items, self.db))

    def _is_refreshing(self) -> bool:
        """Check if a refresh operation is in progress."""
        return self._refresh_worker is not None and self._refresh_worker.is_running

    def action_refresh_feed(self) -> None:
        """Refresh the selected feed."""
        if not self._on_main_screen():
            return

        if self._is_refreshing():
            self.notify("Refresh already in progress", severity="warning")
            return

        table = self.query_one(FeedTable)

        if table.cursor_row < 0 or table.row_count == 0:
            self.notify("No feed selected", severity="warning")
            return

        row_key = table.get_row_at(table.cursor_row)
        feed_id = int(row_key[0])

        self.notify("Refreshing feed...", severity="information")
        self._refresh_worker = self._refresh_feed_worker(feed_id)

    def action_refresh_all(self) -> None:
        """Refresh all feeds."""
        if not self._on_main_screen():
            return

        if self._is_refreshing():
            self.notify("Refresh already in progress", severity="warning")
            return

        feeds_data = self.db.get_all()
        if not feeds_data:
            self.notify("No feeds to refresh", severity="warning")
            return

        self.notify(f"Refreshing {len(feeds_data)} feeds...", severity="information")
        # Use a single worker to refresh all feeds sequentially
        # This prevents multiple workers from triggering concurrent load_feeds calls
        self._refresh_worker = self._refresh_all_feeds_worker([f["id"] for f in feeds_data])

    @work(thread=True)
    def _refresh_all_feeds_worker(self, feed_ids: list[int]) -> None:
        """Refresh multiple feeds in a single background thread.

        This processes feeds sequentially and only triggers one load_feeds
        at the end, preventing race conditions from concurrent updates.
        """
        from datetime import datetime

        total_new = 0
        errors = 0

        for feed_id in feed_ids:
            try:
                feed_data = self.db.find(feed_id)
                if not feed_data:
                    continue

                success, feed_content, error = FeedParser.fetch_feed(feed_data["url"])

                if not success:
                    errors += 1
                    continue

                # Update feed metadata
                self.db.update(
                    feed_id,
                    title=feed_content["title"] or feed_data.get("title"),
                    description=feed_content.get("description"),
                    last_fetched_at=datetime.now().isoformat()
                )

                # Add new items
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
                        total_new += 1

            except Exception:
                errors += 1

        # Single reload after all feeds are processed
        self.call_from_thread(self.load_feeds)

        # Summary notification
        if total_new > 0 or errors > 0:
            msg_parts = []
            if total_new > 0:
                msg_parts.append(f"{total_new} new item{'s' if total_new != 1 else ''}")
            if errors > 0:
                msg_parts.append(f"{errors} error{'s' if errors != 1 else ''}")
            self.call_from_thread(
                self.notify,
                f"Refresh complete: {', '.join(msg_parts)}",
                severity="information" if errors == 0 else "warning"
            )
        else:
            self.call_from_thread(
                self.notify,
                "Refresh complete: no new items",
                severity="information"
            )

    @work(thread=True)
    def _refresh_feed_worker(self, feed_id: int) -> None:
        """Refresh a single feed in background thread."""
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
