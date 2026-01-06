"""Confirmation modal for delete operations."""

from textual.app import ComposeResult
from textual.containers import Container, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Label


class ConfirmDelete(ModalScreen[bool]):
    """Modal to confirm deletion of an item."""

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

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        ("enter", "confirm", "Confirm"),
    ]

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
            item_name: Name of the item being deleted.
            item_type: Type of item (e.g., "routine", "task").
            warning: Optional warning message.
            name: Widget name.
            id: Widget ID.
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

            with Horizontal(classes="buttons"):
                yield Button("Delete", variant="error", id="delete")
                yield Button("Cancel", variant="default", id="cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "delete":
            self.action_confirm()
        elif event.button.id == "cancel":
            self.action_cancel()

    def action_confirm(self) -> None:
        """Confirm deletion."""
        self.dismiss(True)

    def action_cancel(self) -> None:
        """Cancel deletion."""
        self.dismiss(False)
