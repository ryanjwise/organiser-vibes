"""Confirmation dialog widget for feed delete operations."""

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Label


class ConfirmDelete(ModalScreen[bool]):
    """Confirmation dialog for feed deletion.

    This modal screen prompts the user to confirm a delete action.
    Returns True if confirmed, False if cancelled.

    Args:
        title: The title of the feed being deleted
        item_count: Number of items that will be deleted
    """

    BINDINGS = [
        Binding("enter", "confirm", "Confirm", priority=True),
        Binding("escape", "cancel", "Cancel", priority=True),
    ]

    DEFAULT_CSS = """
    ConfirmDelete {
        align: center middle;
    }

    ConfirmDelete > Container {
        width: 50;
        height: auto;
        border: thick $error;
        background: $surface;
        padding: 1 2;
    }

    ConfirmDelete Label {
        width: 100%;
        text-align: center;
        margin-bottom: 1;
    }

    ConfirmDelete .title {
        color: $error;
        text-style: bold;
    }

    ConfirmDelete .warning {
        color: $warning;
    }

    ConfirmDelete .buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    ConfirmDelete Button {
        margin: 0 1;
    }
    """

    def __init__(self, title: str, item_count: int = 0):
        """Initialize the confirmation dialog.

        Args:
            title: Title of the feed being deleted
            item_count: Number of items that will be deleted
        """
        super().__init__()
        self.feed_title = title
        self.item_count = item_count

    def compose(self) -> ComposeResult:
        """Compose the confirmation dialog widgets."""
        with Container():
            yield Label("Delete Feed?", classes="title")
            yield Label(f'"{self.feed_title}"')
            if self.item_count > 0:
                yield Label(
                    f"This will also delete {self.item_count} item(s).",
                    classes="warning"
                )
            yield Label("This action cannot be undone.")
            with Vertical(classes="buttons"):
                yield Button("Delete", variant="error", id="confirm_btn")
                yield Button("Cancel", variant="default", id="cancel_btn")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events.

        Args:
            event: Button pressed event
        """
        if event.button.id == "confirm_btn":
            self.dismiss(True)
        else:
            self.dismiss(False)

    def action_confirm(self) -> None:
        """Confirm deletion via Enter key."""
        self.dismiss(True)

    def action_cancel(self) -> None:
        """Cancel deletion via Escape key."""
        self.dismiss(False)
