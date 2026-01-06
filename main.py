#!/usr/bin/env python3
"""Main entry point for the Organiser application.

This launches the app launcher which allows selecting between multiple apps.
"""

from organiser.apps.routines.app import RoutinesApp
from organiser.apps.rss.app import RSSApp
from organiser.apps.todos.app import TodoApp
from organiser.core.app_registry import AppInfo, register_app
from organiser.launcher import LauncherApp


def main():
    """Launch the Organiser application."""
    # Register available apps
    register_app(
        "todos",
        AppInfo(
            name="Todos",
            description="Manage your tasks and to-do items",
            app_class=TodoApp,
            icon="✓"
        )
    )

    register_app(
        "rss",
        AppInfo(
            name="RSS Reader",
            description="Subscribe to and read RSS feeds",
            app_class=RSSApp,
            icon="📰"
        )
    )

    register_app(
        "routines",
        AppInfo(
            name="Routines",
            description="Daily check-in and progress tracker",
            app_class=RoutinesApp,
            icon="🔄"
        )
    )

    # App launcher loop
    while True:
        # Show launcher and get selected app
        launcher = LauncherApp()
        selected_app_key = launcher.run()

        # If user quit without selecting, exit
        if not selected_app_key:
            break

        # Launch the selected app
        from organiser.core.app_registry import get_app
        app_info = get_app(selected_app_key)
        if app_info:
            app_instance = app_info.app_class()
            app_instance.run()
        # After app exits, loop back to launcher


if __name__ == "__main__":
    main()
