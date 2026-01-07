"""Base application class with shared styles and functionality."""

from textual.app import App


class BaseOrganiserApp(App):
    """Base class for all Organiser apps.

    Provides shared CSS theme including:
    - Color palette variables
    - Screen, Header, Footer base styling
    - DataTable styling (header, cursor, zebra stripes)

    Apps should inherit from this class instead of App directly:

        class MyApp(BaseOrganiserApp):
            CSS_PATH = Path(__file__).parent / "styles.tcss"  # App-specific styles

    The app-specific styles will be combined with the shared theme.
    """

    # Shared CSS theme - combined with each app's CSS_PATH
    CSS = """
    /* =================================================================
       Shared Organiser Theme
       ================================================================= */

    /* Color palette */
    $primary: #0178d4;
    $surface: #1e1e1e;
    $success: #16c60c;
    $warning: #f7630c;
    $error: #e81123;
    $accent: #0099bc;

    /* Base app styling */
    Screen {
        background: $surface;
    }

    Header {
        background: $primary;
    }

    Footer {
        background: $primary;
    }

    /* DataTable styling */
    DataTable {
        height: 100%;
    }

    DataTable > .datatable--header {
        background: $primary;
        color: white;
        text-style: bold;
    }

    DataTable > .datatable--cursor {
        background: $accent 20%;
    }

    DataTable:focus > .datatable--cursor {
        background: $accent 40%;
    }

    DataTable > .datatable--odd-row {
        background: $surface;
    }

    DataTable > .datatable--even-row {
        background: #2a2a2a;
    }

    /* Status colors */
    .status-pending {
        color: $warning;
    }

    .status-in-progress {
        color: $accent;
    }

    .status-completed {
        color: $success;
    }

    /* Empty state styling */
    .empty-state {
        height: 100%;
        align: center middle;
        color: #666;
    }

    .empty-state Label {
        text-align: center;
    }

    .empty-message {
        content-align: center middle;
        text-align: center;
        padding: 2;
        color: $text-muted;
    }

    /* Favorite star */
    .favorite {
        color: $warning;
    }
    """
