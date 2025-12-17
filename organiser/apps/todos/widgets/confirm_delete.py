"""Confirmation dialog widget for delete operations."""

from textual.app import ComposeResult
from textual.containers import Container, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Label


class ConfirmDelete(ModalScreen[bool]):
    """Confirmation dialog for deletion.

    This modal screen prompts the user to confirm a delete action.
    Returns True if confirmed, False if cancelled.

    Args:
        title: The title of the item being deleted
        item_type: Type of item (e.g., "Todo", "Task") for display
    """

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

    ConfirmDelete .buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    ConfirmDelete Button {
        margin: 0 1;
    }
    """

    def __init__(self, title: str, item_type: str = "Todo"):
        """Initialize the confirmation dialog.

        Args:
            title: Title of the item being deleted
            item_type: Type of item (default: "Todo")
        """
        super().__init__()
        self.item_title = title
        self.item_type = item_type

    def compose(self) -> ComposeResult:
        """Compose the confirmation dialog widgets."""
        with Container():
            yield Label(f"Delete {self.item_type}?", classes="title")
            yield Label(f'"{self.item_title}"')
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
