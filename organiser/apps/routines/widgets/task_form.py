"""Task form modal for creating and editing tasks."""

from typing import Optional

from textual.app import ComposeResult
from textual.containers import Container, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Select

from organiser.apps.routines.models import validate_counter_target, validate_task_name


class TaskForm(ModalScreen[Optional[dict]]):
    """Modal form for creating or editing a task."""

    DEFAULT_CSS = """
    TaskForm {
        align: center middle;
    }

    TaskForm > Container {
        width: 55;
        height: auto;
        border: thick $primary;
        background: $surface;
        padding: 1 2;
    }

    TaskForm .title {
        text-align: center;
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
        width: 100%;
    }

    TaskForm .error {
        color: $error;
        margin-bottom: 1;
    }

    TaskForm Label {
        margin-bottom: 0;
        color: $primary;
    }

    TaskForm Input, TaskForm Select {
        margin-bottom: 1;
    }

    TaskForm .counter-section {
        height: auto;
        margin-bottom: 1;
    }

    TaskForm .counter-section.hidden {
        display: none;
    }

    TaskForm .buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    TaskForm Button {
        margin: 0 1;
    }
    """

    BINDINGS = [
        ("ctrl+s", "submit", "Save"),
        ("escape", "cancel", "Cancel"),
    ]

    def __init__(
        self,
        title: str = "New Task",
        task_data: Optional[dict] = None,
        name: str | None = None,
        id: str | None = None,
    ) -> None:
        """Initialize the form.

        Args:
            title: Form title.
            task_data: Existing task data for editing.
            name: Widget name.
            id: Widget ID.
        """
        super().__init__(name=name, id=id)
        self.form_title = title
        self.task_data = task_data
        self.error_message = ""

    def compose(self) -> ComposeResult:
        """Build the form UI."""
        with Container():
            yield Label(self.form_title, classes="title")
            yield Label("", id="error", classes="error")

            yield Label("Task Name")
            yield Input(
                value=self.task_data["name"] if self.task_data else "",
                placeholder="What needs to be done?",
                id="name",
            )

            yield Label("Type")
            yield Select(
                options=[
                    ("Checkbox (done/not done)", "checkbox"),
                    ("Counter (x out of y)", "counter"),
                ],
                value=self.task_data.get("type", "checkbox") if self.task_data else "checkbox",
                id="type",
            )

            # Counter target section (shown only for counter type)
            is_counter = self.task_data and self.task_data.get("type") == "counter"
            with Container(
                classes="counter-section" + ("" if is_counter else " hidden"),
                id="counter-section",
            ):
                yield Label("Target Count")
                yield Input(
                    value=str(self.task_data.get("counter_target", 1)) if self.task_data else "1",
                    placeholder="e.g., 10",
                    id="counter_target",
                )

            with Horizontal(classes="buttons"):
                yield Button("Save", variant="primary", id="save")
                yield Button("Cancel", variant="default", id="cancel")

    def on_mount(self) -> None:
        """Focus the name input on mount."""
        self.query_one("#name", Input).focus()

    def on_select_changed(self, event: Select.Changed) -> None:
        """Handle type selection change."""
        if event.select.id == "type":
            counter_section = self.query_one("#counter-section", Container)
            if event.value == "counter":
                counter_section.remove_class("hidden")
            else:
                counter_section.add_class("hidden")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "save":
            self.action_submit()
        elif event.button.id == "cancel":
            self.action_cancel()

    def action_submit(self) -> None:
        """Validate and submit the form."""
        name_input = self.query_one("#name", Input)
        type_select = self.query_one("#type", Select)
        counter_input = self.query_one("#counter_target", Input)

        name = name_input.value.strip()
        task_type = type_select.value
        counter_target_str = counter_input.value.strip()

        # Validate name
        valid, error = validate_task_name(name)
        if not valid:
            self._show_error(error)
            name_input.focus()
            return

        # Validate counter target if counter type
        counter_target = 1
        if task_type == "counter":
            try:
                counter_target = int(counter_target_str)
            except ValueError:
                self._show_error("Counter target must be a number")
                counter_input.focus()
                return

            valid, error = validate_counter_target(counter_target)
            if not valid:
                self._show_error(error)
                counter_input.focus()
                return

        result = {
            "name": name,
            "type": task_type,
            "counter_target": counter_target,
        }

        # Include ID if editing
        if self.task_data:
            result["id"] = self.task_data["id"]

        self.dismiss(result)

    def action_cancel(self) -> None:
        """Cancel and close the form."""
        self.dismiss(None)

    def _show_error(self, message: str) -> None:
        """Display an error message."""
        error_label = self.query_one("#error", Label)
        error_label.update(message)
