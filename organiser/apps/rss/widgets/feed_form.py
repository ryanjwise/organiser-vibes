"""Feed form widget for creating and editing RSS feeds."""

from typing import Optional

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label

from ..models import validate_feed_title, validate_url


class FeedForm(ModalScreen[Optional[dict]]):
    """Modal form for creating or editing an RSS feed.

    Returns a dict with feed data if submitted, None if cancelled.
    """

    BINDINGS = [
        Binding("ctrl+s", "submit", "Submit", show=True, priority=True),
        Binding("escape", "cancel", "Cancel", show=True, priority=True),
    ]

    DEFAULT_CSS = """
    FeedForm {
        align: center middle;
    }

    FeedForm > Container {
        width: 70;
        height: auto;
        border: thick $primary;
        background: $surface;
        padding: 1 2;
    }

    FeedForm Label {
        margin-bottom: 1;
        color: $primary;
    }

    FeedForm Input {
        margin-bottom: 1;
    }

    FeedForm .buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    FeedForm Button {
        margin: 0 1;
    }

    FeedForm .error {
        color: $error;
        margin-bottom: 1;
    }

    FeedForm .hint {
        color: $text-muted;
        margin-bottom: 1;
    }
    """

    def __init__(
        self,
        title: str = "Add Feed",
        feed_data: Optional[dict] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ):
        """Initialize the form.

        Args:
            title: Form title
            feed_data: Existing feed data for editing (optional)
            name: Widget name
            id: Widget ID
            classes: Widget classes
        """
        super().__init__(name=name, id=id, classes=classes)
        self.form_title = title
        self.feed_data = feed_data or {}
        self.error_message = ""

    def compose(self) -> ComposeResult:
        """Compose the form widgets."""
        with Container():
            yield Label(self.form_title)

            if self.error_message:
                yield Label(self.error_message, classes="error")

            yield Label("Feed URL:")
            yield Input(
                value=self.feed_data.get("url", ""),
                placeholder="https://example.com/feed.xml",
                id="url_input",
            )
            yield Label("Enter the RSS or Atom feed URL", classes="hint")

            yield Label("Title (optional):")
            yield Input(
                value=self.feed_data.get("title", "") or "",
                placeholder="Leave blank to use feed title",
                id="title_input",
            )
            yield Label("Override the feed's default title", classes="hint")

            with Vertical(classes="buttons"):
                yield Button("Submit", variant="primary", id="submit_btn")
                yield Button("Cancel", variant="default", id="cancel_btn")

    @on(Button.Pressed, "#submit_btn")
    def handle_submit(self) -> None:
        """Handle form submission with validation."""
        # Get form values
        url = self.query_one("#url_input", Input).value.strip()
        title = self.query_one("#title_input", Input).value.strip() or None

        # Validate URL
        is_valid, error = validate_url(url)
        if not is_valid:
            self.show_error(error or "Invalid URL")
            return

        # Validate title (if provided)
        if title:
            is_valid, error = validate_feed_title(title)
            if not is_valid:
                self.show_error(error or "Invalid title")
                return

        # Build result dict
        result = {
            "url": url,
            "title": title,
        }

        # If editing, include the ID
        if "id" in self.feed_data:
            result["id"] = self.feed_data["id"]

        self.dismiss(result)

    @on(Button.Pressed, "#cancel_btn")
    def handle_cancel(self) -> None:
        """Handle form cancellation."""
        self.dismiss(None)

    def action_submit(self) -> None:
        """Action handler for submit keyboard shortcut."""
        self.handle_submit()

    def action_cancel(self) -> None:
        """Action handler for cancel keyboard shortcut."""
        self.handle_cancel()

    def show_error(self, message: str) -> None:
        """Show an error message in the form.

        Args:
            message: Error message to display
        """
        self.error_message = message
        # Refresh the form to show the error
        self.refresh(recompose=True)
