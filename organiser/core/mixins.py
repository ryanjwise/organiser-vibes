"""Shared mixins for the organiser apps."""

from textual.binding import Binding
from textual.widgets import DataTable


class VimNavigationMixin:
    """Mixin providing vim-style navigation for DataTable apps.

    Classes using this mixin must implement `_get_navigation_table()` to return
    the DataTable to navigate, or None if no table is available.

    Usage:
        class MyApp(App, VimNavigationMixin):
            BINDINGS = [
                *VimNavigationMixin.VIM_BINDINGS,
                # ... other bindings
            ]

            def _get_navigation_table(self) -> DataTable | None:
                try:
                    return self.query_one(MyTable)
                except NoMatches:
                    return None
    """

    # Standard vim navigation bindings (hidden from footer)
    VIM_BINDINGS = [
        Binding("j", "move_down", "Down", show=False),
        Binding("k", "move_up", "Up", show=False),
        Binding("g", "move_top", "Top", show=False),
        Binding("G", "move_bottom", "Bottom", show=False),
    ]

    def _get_navigation_table(self) -> DataTable | None:
        """Get the DataTable to navigate.

        Override this method to return the appropriate table for your app.
        Return None if no table is available or the table isn't mounted yet.

        Returns:
            DataTable or None
        """
        raise NotImplementedError(
            "Classes using VimNavigationMixin must implement _get_navigation_table()"
        )

    def action_move_down(self) -> None:
        """Move cursor down in the table (vim j key)."""
        table = self._get_navigation_table()
        if table and table.row_count > 0:
            table.action_cursor_down()

    def action_move_up(self) -> None:
        """Move cursor up in the table (vim k key)."""
        table = self._get_navigation_table()
        if table and table.row_count > 0:
            table.action_cursor_up()

    def action_move_top(self) -> None:
        """Move cursor to top of table (vim g key)."""
        table = self._get_navigation_table()
        if table and table.row_count > 0:
            table.move_cursor(row=0)

    def action_move_bottom(self) -> None:
        """Move cursor to bottom of table (vim G key)."""
        table = self._get_navigation_table()
        if table and table.row_count > 0:
            table.move_cursor(row=table.row_count - 1)
