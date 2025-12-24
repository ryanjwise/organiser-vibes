"""Save note modal widget for RSS feed items."""

from typing import Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label


class SaveNoteModal(ModalScreen[Optional[str]]):
    """Modal dialog for adding a note when saving an item.

    Returns the note string if saved, None if cancelled.
    An empty string means save without a note.
    """

    BINDINGS = [
        Binding("ctrl+s", "save", "Save", show=True, priority=True),
        Binding("escape", "cancel", "Cancel", show=True, priority=True),
    ]

    DEFAULT_CSS = """
    SaveNoteModal {
        align: center middle;
    }

    SaveNoteModal > Container {
        width: 60;
        height: auto;
        border: thick $primary;
        background: $surface;
        padding: 1 2;
    }

    SaveNoteModal .title {
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
    }

    SaveNoteModal .hint {
        color: $text-muted;
        margin-bottom: 1;
    }

    SaveNoteModal Input {
        margin-bottom: 1;
    }

    SaveNoteModal .buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    SaveNoteModal Button {
        margin: 0 1;
    }
    """

    def __init__(
        self,
        item_title: str,
        existing_note: Optional[str] = None,
        edit_mode: bool = False
    ):
        """Initialize the save note modal.

        Args:
            item_title: Title of the item being saved
            existing_note: Existing note if editing
            edit_mode: If True, show "Edit Note" instead of "Save Item"
        """
        super().__init__()
        self.item_title = item_title
        self.existing_note = existing_note or ""
        self.edit_mode = edit_mode

    def compose(self) -> ComposeResult:
        """Compose the modal widgets."""
        title = "Edit Note" if self.edit_mode else "Save Item"
        with Container():
            yield Label(title, classes="title")
            # Show truncated item title
            display_title = self.item_title
            if len(display_title) > 50:
                display_title = display_title[:47] + "..."
            yield Label(f'"{display_title}"', classes="hint")
            yield Label("Note (optional):")
            yield Input(
                value=self.existing_note,
                placeholder="Why are you saving this?",
                id="note_input"
            )
            with Vertical(classes="buttons"):
                yield Button("Save", variant="primary", id="save_btn")
                yield Button("Cancel", variant="default", id="cancel_btn")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events."""
        if event.button.id == "save_btn":
            self._do_save()
        else:
            self.dismiss(None)

    def action_save(self) -> None:
        """Save action via keyboard shortcut."""
        self._do_save()

    def action_cancel(self) -> None:
        """Cancel action via keyboard shortcut."""
        self.dismiss(None)

    def _do_save(self) -> None:
        """Perform the save operation."""
        note = self.query_one("#note_input", Input).value.strip()
        # Return the note (empty string is valid - means save without note)
        self.dismiss(note)
