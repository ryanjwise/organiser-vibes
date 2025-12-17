"""Todo model and business logic."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


def format_status(status: str) -> str:
    """Format status string for display.

    Converts underscore-separated status values to title case for display.
    Example: 'in_progress' -> 'In Progress'

    Args:
        status: The raw status string (e.g., 'in_progress', 'pending')

    Returns:
        Formatted status string (e.g., 'In Progress', 'Pending')
    """
    return status.replace("_", " ").title()


@dataclass
class Todo:
    """Represents a todo item.

    This is a simple data class that represents a todo item with validation
    and helper methods.
    """

    id: int
    title: str
    description: Optional[str]
    status: str
    created_at: str
    updated_at: str
    completed_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Todo":
        """Create a Todo from a database row dictionary.

        Args:
            data: Dictionary from database row

        Returns:
            Todo: A new Todo instance
        """
        return cls(
            id=data["id"],
            title=data["title"],
            description=data.get("description"),
            status=data["status"],
            created_at=data["created_at"],
            updated_at=data["updated_at"],
            completed_at=data.get("completed_at"),
        )

    def to_dict(self) -> dict:
        """Convert Todo to a dictionary.

        Returns:
            dict: Dictionary representation
        """
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "completed_at": self.completed_at,
        }

    @property
    def is_pending(self) -> bool:
        """Check if todo is pending."""
        return self.status == "pending"

    @property
    def is_in_progress(self) -> bool:
        """Check if todo is in progress."""
        return self.status == "in_progress"

    @property
    def is_completed(self) -> bool:
        """Check if todo is completed."""
        return self.status == "completed"

    @property
    def status_display(self) -> str:
        """Get a display-friendly status string."""
        return format_status(self.status)

    @property
    def created_date(self) -> str:
        """Get formatted creation date."""
        try:
            dt = datetime.fromisoformat(self.created_at)
            return dt.strftime("%Y-%m-%d %H:%M")
        except (ValueError, TypeError):
            return self.created_at

    @property
    def updated_date(self) -> str:
        """Get formatted update date."""
        try:
            dt = datetime.fromisoformat(self.updated_at)
            return dt.strftime("%Y-%m-%d %H:%M")
        except (ValueError, TypeError):
            return self.updated_at

    def __str__(self) -> str:
        """String representation."""
        return f"Todo(id={self.id}, title='{self.title}', status='{self.status}')"


def validate_status(status: str) -> bool:
    """Validate that a status is valid.

    Args:
        status: The status to validate

    Returns:
        bool: True if valid, False otherwise
    """
    return status in ("pending", "in_progress", "completed")


def validate_title(title: str) -> tuple[bool, Optional[str]]:
    """Validate a todo title.

    Args:
        title: The title to validate

    Returns:
        tuple: (is_valid, error_message)
    """
    if not title:
        return False, "Title cannot be empty"

    if len(title) > 200:
        return False, "Title must be 200 characters or less"

    return True, None


def validate_description(description: Optional[str]) -> tuple[bool, Optional[str]]:
    """Validate a todo description.

    Args:
        description: The description to validate

    Returns:
        tuple: (is_valid, error_message)
    """
    if description and len(description) > 1000:
        return False, "Description must be 1000 characters or less"

    return True, None
