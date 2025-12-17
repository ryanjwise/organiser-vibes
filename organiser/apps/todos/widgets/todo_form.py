"""Todo form widget for creating and editing todos."""

from typing import Optional

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Select, TextArea

from ..models import validate_description, validate_status, validate_title


class TodoForm(ModalScreen[Optional[dict]]):
    """Modal form for creating or editing a todo.

    Returns a dict with todo data if submitted, None if cancelled.
    """

    BINDINGS = [
        Binding("ctrl+s", "submit", "Submit", show=True, priority=True),
        Binding("escape", "cancel", "Cancel", show=True, priority=True),
    ]

    DEFAULT_CSS = """
    TodoForm {
        align: center middle;
    }

    TodoForm > Container {
        width: 60;
        height: auto;
        border: thick $primary;
        background: $surface;
        padding: 1 2;
    }

    TodoForm Label {
        margin-bottom: 1;
        color: $primary;
    }

    TodoForm Input, TodoForm TextArea, TodoForm Select {
        margin-bottom: 1;
    }

    TodoForm .buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    TodoForm Button {
        margin: 0 1;
    }

    TodoForm .error {
        color: $error;
        margin-bottom: 1;
    }
    """

    def __init__(
        self,
        title: str = "Create Todo",
        todo_data: Optional[dict] = None,
        name: Optional[str] = None,
        id: Optional[str] = None,
        classes: Optional[str] = None,
    ):
        """Initialize the form.

        Args:
            title: Form title
            todo_data: Existing todo data for editing (optional)
            name: Widget name
            id: Widget ID
            classes: Widget classes
        """
        super().__init__(name=name, id=id, classes=classes)
        self.form_title = title
        self.todo_data = todo_data or {}
        self.error_message = ""

    def compose(self) -> ComposeResult:
        """Compose the form widgets."""
        with Container():
            yield Label(self.form_title)

            if self.error_message:
                yield Label(self.error_message, classes="error")

            yield Label("Title:")
            yield Input(
                value=self.todo_data.get("title", ""),
                placeholder="Enter todo title",
                id="title_input",
            )

            yield Label("Description:")
            yield TextArea(
                text=self.todo_data.get("description", "") or "",
                id="description_input",
            )

            yield Label("Status:")
            yield Select(
                options=[
                    ("Pending", "pending"),
                    ("In Progress", "in_progress"),
                    ("Completed", "completed"),
                ],
                value=self.todo_data.get("status", "pending"),
                id="status_select",
            )

            with Vertical(classes="buttons"):
                yield Button("Submit", variant="primary", id="submit_btn")
                yield Button("Cancel", variant="default", id="cancel_btn")

    @on(Button.Pressed, "#submit_btn")
    def handle_submit(self) -> None:
        """Handle form submission with validation."""
        # Get form values
        title = self.query_one("#title_input", Input).value.strip()
        description_widget = self.query_one("#description_input", TextArea)
        description = description_widget.text.strip() if description_widget.text else None
        status = str(self.query_one("#status_select", Select).value)

        # Validate inputs
        is_valid, error = validate_title(title)
        if not is_valid:
            self.show_error(error or "Invalid title")
            return

        is_valid, error = validate_description(description)
        if not is_valid:
            self.show_error(error or "Invalid description")
            return

        if not validate_status(status):
            self.show_error(f"Invalid status: {status}")
            return

        # Build result dict
        result = {
            "title": title,
            "description": description,
            "status": status,
        }

        # If editing, include the ID
        if "id" in self.todo_data:
            result["id"] = self.todo_data["id"]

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
