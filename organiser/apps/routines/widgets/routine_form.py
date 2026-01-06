"""Routine form modal for creating and editing routines."""

from typing import Optional

from textual.app import ComposeResult
from textual.containers import Container, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Checkbox, Input, Label, TextArea

from organiser.apps.routines.models import validate_routine_name


class RoutineForm(ModalScreen[Optional[dict]]):
    """Modal form for creating or editing a routine."""

    DEFAULT_CSS = """
    RoutineForm {
        align: center middle;
    }

    RoutineForm > Container {
        width: 60;
        height: auto;
        border: thick $primary;
        background: $surface;
        padding: 1 2;
    }

    RoutineForm .title {
        text-align: center;
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
        width: 100%;
    }

    RoutineForm .error {
        color: $error;
        margin-bottom: 1;
    }

    RoutineForm Label {
        margin-bottom: 0;
        color: $primary;
    }

    RoutineForm Input, RoutineForm TextArea {
        margin-bottom: 1;
    }

    RoutineForm TextArea {
        height: 4;
    }

    RoutineForm Checkbox {
        margin-bottom: 1;
    }

    RoutineForm .buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    RoutineForm Button {
        margin: 0 1;
    }
    """

    BINDINGS = [
        ("ctrl+s", "submit", "Save"),
        ("escape", "cancel", "Cancel"),
    ]

    def __init__(
        self,
        title: str = "New Routine",
        routine_data: Optional[dict] = None,
        name: str | None = None,
        id: str | None = None,
    ) -> None:
        """Initialize the form.

        Args:
            title: Form title.
            routine_data: Existing routine data for editing.
            name: Widget name.
            id: Widget ID.
        """
        super().__init__(name=name, id=id)
        self.form_title = title
        self.routine_data = routine_data
        self.error_message = ""

    def compose(self) -> ComposeResult:
        """Build the form UI."""
        with Container():
            yield Label(self.form_title, classes="title")
            yield Label("", id="error", classes="error")

            yield Label("Name")
            yield Input(
                value=self.routine_data["name"] if self.routine_data else "",
                placeholder="Routine name",
                id="name",
            )

            yield Label("Description (optional)")
            yield TextArea(
                text=self.routine_data.get("description") or "" if self.routine_data else "",
                id="description",
            )

            yield Checkbox(
                "Favorite",
                value=bool(self.routine_data.get("is_favorite")) if self.routine_data else False,
                id="favorite",
            )

            with Horizontal(classes="buttons"):
                yield Button("Save", variant="primary", id="save")
                yield Button("Cancel", variant="default", id="cancel")

    def on_mount(self) -> None:
        """Focus the name input on mount."""
        self.query_one("#name", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "save":
            self.action_submit()
        elif event.button.id == "cancel":
            self.action_cancel()

    def action_submit(self) -> None:
        """Validate and submit the form."""
        name_input = self.query_one("#name", Input)
        description_area = self.query_one("#description", TextArea)
        favorite_checkbox = self.query_one("#favorite", Checkbox)

        name = name_input.value.strip()
        description = description_area.text.strip() or None
        is_favorite = favorite_checkbox.value

        # Validate
        valid, error = validate_routine_name(name)
        if not valid:
            self._show_error(error)
            name_input.focus()
            return

        result = {
            "name": name,
            "description": description,
            "is_favorite": is_favorite,
        }

        # Include ID if editing
        if self.routine_data:
            result["id"] = self.routine_data["id"]

        self.dismiss(result)

    def action_cancel(self) -> None:
        """Cancel and close the form."""
        self.dismiss(None)

    def _show_error(self, message: str) -> None:
        """Display an error message."""
        error_label = self.query_one("#error", Label)
        error_label.update(message)
