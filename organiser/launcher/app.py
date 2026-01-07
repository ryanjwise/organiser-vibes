"""Launcher application - main menu for selecting apps."""

from pathlib import Path

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, VerticalScroll
from textual.widgets import Footer, Header, Label, ListItem, ListView

from organiser.core.app_registry import list_apps
from organiser.core.base_app import BaseOrganiserApp


class LauncherApp(BaseOrganiserApp):
    """Launcher application for selecting which app to run.

    This app displays a menu of available apps and launches the selected one.
    """

    # CSS file for styling
    CSS_PATH = Path(__file__).parent / "styles.tcss"

    # Keyboard bindings
    BINDINGS = [
        Binding("q", "quit", "Quit", priority=True),
        Binding("j", "move_down", "Down", show=False),
        Binding("k", "move_up", "Up", show=False),
        Binding("g", "move_top", "Top", show=False),
        Binding("G", "move_bottom", "Bottom", show=False),
    ]

    def compose(self) -> ComposeResult:
        """Build the launcher UI.

        Yields:
            Widget: UI components
        """
        yield Header()
        with VerticalScroll():
            yield Label("Welcome to Organiser", id="welcome-message")
            yield Label("Select an app to launch:", id="subtitle")
            yield ListView(id="app-list")
        yield Footer()

    def on_mount(self) -> None:
        """Called when the app is mounted."""
        self.title = "Organiser"
        self.sub_title = "Select an app"

        # Populate the app list
        list_view = self.query_one("#app-list", ListView)
        apps = list_apps()

        if not apps:
            list_view.append(ListItem(Label("No apps available")))
        else:
            for key, app_info in apps.items():
                # Create list item with icon (if available), name, and description
                icon = f"{app_info.icon} " if app_info.icon else ""
                label_text = f"{icon}{app_info.name}\n  {app_info.description}"
                list_item = ListItem(Label(label_text), id=f"app-{key}")
                list_view.append(list_item)

        # Focus the list view
        list_view.focus()

    @on(ListView.Selected)
    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle app selection.

        Args:
            event: ListView.Selected event
        """
        # Extract app key from the list item ID
        item_id = event.item.id
        if item_id and item_id.startswith("app-"):
            app_key = item_id[4:]  # Remove "app-" prefix
            self.launch_app(app_key)

    def launch_app(self, app_key: str) -> None:
        """Launch the selected app.

        Args:
            app_key: The app identifier
        """
        apps = list_apps()
        app_info = apps.get(app_key)

        if app_info:
            # Exit the launcher and return the app key
            # main.py will handle launching the actual app
            self.exit(app_key)

    def action_move_down(self) -> None:
        """Move cursor down in list."""
        list_view = self.query_one(ListView)
        list_view.action_cursor_down()

    def action_move_up(self) -> None:
        """Move cursor up in list."""
        list_view = self.query_one(ListView)
        list_view.action_cursor_up()

    def action_move_top(self) -> None:
        """Move cursor to top of list."""
        list_view = self.query_one(ListView)
        if len(list_view) > 0:
            list_view.index = 0

    def action_move_bottom(self) -> None:
        """Move cursor to bottom of list."""
        list_view = self.query_one(ListView)
        count = len(list_view)
        if count > 0:
            list_view.index = count - 1
