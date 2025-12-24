"""Feed details modal widget for displaying feed information."""

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Footer, Label, Static

from organiser.apps.rss.models import Feed, format_date


class FeedDetails(ModalScreen[None]):
    """Modal screen for displaying feed details.

    Shows comprehensive information about a feed including URL,
    description, fetch status, and item count.
    """

    BINDINGS = [
        Binding("escape", "close", "Close", priority=True),
        Binding("q", "close", "Close", show=False),
    ]

    DEFAULT_CSS = """
    FeedDetails {
        align: center middle;
    }

    FeedDetails > Container {
        width: 70;
        height: auto;
        max-height: 80%;
        border: thick $primary;
        background: $surface;
        padding: 1 2;
    }

    FeedDetails .title {
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
    }

    FeedDetails .section-label {
        color: $text-muted;
        margin-top: 1;
    }

    FeedDetails .section-value {
        margin-bottom: 1;
    }

    FeedDetails .description {
        color: $text;
        margin-top: 1;
    }
    """

    def __init__(self, feed: Feed, item_count: int = 0):
        """Initialize the feed details screen.

        Args:
            feed: The feed to display details for
            item_count: Number of items in this feed
        """
        super().__init__()
        self.feed = feed
        self.item_count = item_count

    def compose(self) -> ComposeResult:
        """Compose the feed details screen."""
        with Container():
            yield Label(self.feed.display_title, classes="title")

            yield Label("URL", classes="section-label")
            yield Static(self.feed.url, classes="section-value")

            yield Label("Last Fetched", classes="section-label")
            last_fetched = format_date(self.feed.last_fetched_at) if self.feed.last_fetched_at else "Never"
            yield Static(last_fetched, classes="section-value")

            yield Label("Items", classes="section-label")
            yield Static(str(self.item_count), classes="section-value")

            if self.feed.description:
                yield Label("Description", classes="section-label")
                yield Static(self.feed.description, classes="description")

        yield Footer()

    def action_close(self) -> None:
        """Close the details screen."""
        self.dismiss(None)
