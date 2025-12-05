#!/usr/bin/env python3
"""Main entry point for the Organiser application.

For Phase 1, this directly launches the Todo app.
In future phases, this will show a main menu to choose between apps.
"""

from organiser.apps.todos.app import TodoApp


def main():
    """Launch the Organiser application."""
    app = TodoApp()
    app.run()


if __name__ == "__main__":
    main()
