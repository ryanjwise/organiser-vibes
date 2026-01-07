"""Shared confirmation dialog widget for delete operations."""

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Label


class ConfirmDelete(ModalScreen[bool]):
    """Reusable confirmation dialog for delete operations.

    This modal screen prompts the user to confirm a delete action.
    Returns True if confirmed, False if cancelled.

    Usage:
        def action_delete(self):
            self.push_screen(
                ConfirmDelete(
                    item_name="My Item",
                    item_type="todo",
                    warning="This will also delete related data."
                ),
                callback=self.handle_delete_confirmed
            )

        def handle_delete_confirmed(self, confirmed: bool) -> None:
            if confirmed:
                # Perform deletion
                pass
    """

    # Keyboard shortcuts for quick responses
    # Note: Enter binding omitted - it conflicts with button focus behavior
    BINDINGS = [
        Binding("y", "confirm", "Yes", priority=True),
        Binding("n", "cancel", "No", priority=True),
        Binding("escape", "cancel", "Cancel", show=False, priority=True),
        Binding("q", "cancel", "Quit", show=False, priority=True),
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

    ConfirmDelete .title {
        text-align: center;
        text-style: bold;
        color: $error;
        margin-bottom: 1;
        width: 100%;
    }

    ConfirmDelete .item-name {
        text-align: center;
        margin-bottom: 1;
        width: 100%;
    }

    ConfirmDelete .warning {
        text-align: center;
        color: $warning;
        margin-bottom: 1;
        width: 100%;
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

    def __init__(
        self,
        item_name: str,
        item_type: str = "item",
        warning: str | None = None,
        name: str | None = None,
        id: str | None = None,
    ) -> None:
        """Initialize the confirmation dialog.

        Args:
            item_name: Name of the item being deleted (displayed in quotes).
            item_type: Type of item (e.g., "todo", "feed", "routine").
                      Will be title-cased in the dialog header.
            warning: Optional warning message displayed below the item name.
            name: Widget name (passed to parent).
            id: Widget ID (passed to parent).
        """
        super().__init__(name=name, id=id)
        self.item_name = item_name
        self.item_type = item_type
        self.warning = warning

    def compose(self) -> ComposeResult:
        """Build the dialog UI."""
        with Container():
            yield Label(f"Delete {self.item_type.title()}?", classes="title")
            yield Label(f'"{self.item_name}"', classes="item-name")

            if self.warning:
                yield Label(self.warning, classes="warning")

            yield Label("This action cannot be undone.", classes="item-name")

            with Horizontal(classes="buttons"):
                yield Button("Cancel", variant="default", id="cancel")
                yield Button("Delete", variant="error", id="delete")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        event.stop()  # Prevent event from bubbling
        if event.button.id == "delete":
            self.dismiss(True)
        elif event.button.id == "cancel":
            self.dismiss(False)

    def action_confirm(self) -> None:
        """Confirm deletion (y key)."""
        self.dismiss(True)

    def action_cancel(self) -> None:
        """Cancel deletion (n/Escape/q key)."""
        self.dismiss(False)
