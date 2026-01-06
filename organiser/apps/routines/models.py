"""Data models for the Routines app."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Optional

TaskType = Literal["checkbox", "counter"]
ExecutionItemStatus = Literal["pending", "done", "skipped"]

# Configuration constants
DEFAULT_CLEANUP_DAYS = 30
DEFAULT_EXECUTION_NAME_FORMAT = "%y%m%d-%H:%M"


@dataclass
class Routine:
    """Represents a reusable routine template."""

    id: int
    name: str
    description: Optional[str]
    is_favorite: bool
    created_at: str
    updated_at: str

    @classmethod
    def from_dict(cls, data: dict) -> "Routine":
        """Create a Routine from a database row dictionary."""
        return cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description"),
            is_favorite=bool(data.get("is_favorite", False)),
            created_at=data["created_at"],
            updated_at=data["updated_at"],
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "is_favorite": self.is_favorite,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


@dataclass
class Task:
    """Represents a task within a routine template."""

    id: int
    routine_id: int
    name: str
    type: TaskType
    task_order: int
    counter_target: int
    created_at: str
    updated_at: str

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        """Create a Task from a database row dictionary."""
        return cls(
            id=data["id"],
            routine_id=data["routine_id"],
            name=data["name"],
            type=data.get("type", "checkbox"),
            task_order=data["task_order"],
            counter_target=data.get("counter_target", 1),
            created_at=data["created_at"],
            updated_at=data["updated_at"],
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "routine_id": self.routine_id,
            "name": self.name,
            "type": self.type,
            "task_order": self.task_order,
            "counter_target": self.counter_target,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @property
    def is_checkbox(self) -> bool:
        """Check if this is a checkbox task."""
        return self.type == "checkbox"

    @property
    def is_counter(self) -> bool:
        """Check if this is a counter task."""
        return self.type == "counter"


@dataclass
class Execution:
    """Represents an instance of running through a routine."""

    id: int
    routine_id: int
    name: str
    is_locked: bool
    started_at: str
    completed_at: Optional[str]
    created_at: str
    updated_at: str
    # Optional computed fields (populated by queries with JOINs)
    progress_percent: float = 0.0
    routine_name: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Execution":
        """Create an Execution from a database row dictionary."""
        return cls(
            id=data["id"],
            routine_id=data["routine_id"],
            name=data["name"],
            is_locked=bool(data.get("is_locked", False)),
            started_at=data["started_at"],
            completed_at=data.get("completed_at"),
            created_at=data["created_at"],
            updated_at=data["updated_at"],
            progress_percent=data.get("progress_percent", 0.0),
            routine_name=data.get("routine_name"),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "routine_id": self.routine_id,
            "name": self.name,
            "is_locked": self.is_locked,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "progress_percent": self.progress_percent,
            "routine_name": self.routine_name,
        }

    @property
    def is_complete(self) -> bool:
        """Check if the execution has been marked complete."""
        return self.completed_at is not None

    @property
    def display_date(self) -> str:
        """Format started_at for display (YYMMDD-HH:MM)."""
        try:
            dt = datetime.fromisoformat(self.started_at)
            return dt.strftime(DEFAULT_EXECUTION_NAME_FORMAT)
        except (ValueError, TypeError):
            return self.started_at


@dataclass
class ExecutionItem:
    """Tracks task completion within an execution."""

    id: int
    execution_id: int
    task_id: int
    status: ExecutionItemStatus
    counter_value: int
    updated_at: str
    # Optional joined fields (populated by queries with JOINs)
    task_name: Optional[str] = None
    task_type: Optional[TaskType] = None
    counter_target: Optional[int] = None
    task_order: Optional[int] = None

    @classmethod
    def from_dict(cls, data: dict) -> "ExecutionItem":
        """Create an ExecutionItem from a database row dictionary."""
        return cls(
            id=data["id"],
            execution_id=data["execution_id"],
            task_id=data["task_id"],
            status=data.get("status", "pending"),
            counter_value=data.get("counter_value", 0),
            updated_at=data["updated_at"],
            task_name=data.get("task_name"),
            task_type=data.get("task_type"),
            counter_target=data.get("counter_target"),
            task_order=data.get("task_order"),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "execution_id": self.execution_id,
            "task_id": self.task_id,
            "status": self.status,
            "counter_value": self.counter_value,
            "updated_at": self.updated_at,
            "task_name": self.task_name,
            "task_type": self.task_type,
            "counter_target": self.counter_target,
            "task_order": self.task_order,
        }

    @property
    def is_pending(self) -> bool:
        """Check if the item is pending."""
        return self.status == "pending"

    @property
    def is_done(self) -> bool:
        """Check if the item is done."""
        return self.status == "done"

    @property
    def is_skipped(self) -> bool:
        """Check if the item is skipped."""
        return self.status == "skipped"

    @property
    def progress_display(self) -> str:
        """Display progress for counter tasks (e.g., '3/10')."""
        if self.task_type == "counter" and self.counter_target:
            return f"{self.counter_value}/{self.counter_target}"
        return ""


# Validation functions


def validate_routine_name(name: str) -> tuple[bool, Optional[str]]:
    """Validate a routine name.

    Returns:
        Tuple of (is_valid, error_message). Error is None if valid.
    """
    if not name or not name.strip():
        return False, "Name is required"
    if len(name) > 100:
        return False, "Name must be 100 characters or less"
    return True, None


def validate_task_name(name: str) -> tuple[bool, Optional[str]]:
    """Validate a task name.

    Returns:
        Tuple of (is_valid, error_message). Error is None if valid.
    """
    if not name or not name.strip():
        return False, "Task name is required"
    if len(name) > 200:
        return False, "Task name must be 200 characters or less"
    return True, None


def validate_counter_target(target: int) -> tuple[bool, Optional[str]]:
    """Validate a counter target value.

    Returns:
        Tuple of (is_valid, error_message). Error is None if valid.
    """
    if target < 1:
        return False, "Counter target must be at least 1"
    if target > 1000:
        return False, "Counter target must be 1000 or less"
    return True, None


def calculate_progress(items: list[ExecutionItem]) -> float:
    """Calculate progress percentage for an execution.

    Formula: done_count / (total - skipped_count)
    Skipped items are excluded from the denominator.

    Returns:
        Progress as a percentage (0.0 to 100.0).
        Returns 100.0 if the list is empty or all items are skipped.
    """
    if not items:
        return 100.0

    done_count = sum(1 for item in items if item.is_done)
    skipped_count = sum(1 for item in items if item.is_skipped)
    total = len(items)

    denominator = total - skipped_count
    if denominator == 0:
        return 100.0  # All items skipped = nothing to do = complete

    return (done_count / denominator) * 100
