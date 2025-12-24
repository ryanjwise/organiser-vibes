"""App registry for managing multiple apps in the organiser."""

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class AppInfo:
    """Information about an app in the organiser.

    Attributes:
        name: Human-readable app name (e.g., "Todos", "RSS Reader")
        description: Brief description of the app
        app_class: The app class (extends textual.app.App)
        icon: Optional emoji or symbol for display
    """
    name: str
    description: str
    app_class: Any  # Type hint for Textual App class
    icon: str = ""


# Global app registry
APPS: dict[str, AppInfo] = {}


def register_app(key: str, info: AppInfo) -> None:
    """Register an app in the global registry.

    Args:
        key: Unique identifier for the app (e.g., "todos", "rss")
        info: AppInfo containing app metadata
    """
    APPS[key] = info


def get_app(key: str) -> Optional[AppInfo]:
    """Get an app from the registry.

    Args:
        key: The app identifier

    Returns:
        AppInfo if found, None otherwise
    """
    return APPS.get(key)


def list_apps() -> dict[str, AppInfo]:
    """Get all registered apps.

    Returns:
        Dictionary of all registered apps
    """
    return APPS.copy()
