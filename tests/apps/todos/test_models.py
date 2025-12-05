"""Tests for todo models and business logic."""

import pytest

from organiser.apps.todos.models import (
    Todo,
    validate_description,
    validate_status,
    validate_title,
)


class TestTodoModel:
    """Tests for the Todo model."""

    def test_create_todo_from_dict(self):
        """Test creating a Todo from a dictionary."""
        data = {
            "id": 1,
            "title": "Test todo",
            "description": "Test description",
            "status": "pending",
            "created_at": "2024-01-01 10:00:00",
            "updated_at": "2024-01-01 10:00:00",
            "completed_at": None,
        }

        todo = Todo.from_dict(data)

        assert todo.id == 1
        assert todo.title == "Test todo"
        assert todo.description == "Test description"
        assert todo.status == "pending"
        assert todo.created_at == "2024-01-01 10:00:00"
        assert todo.updated_at == "2024-01-01 10:00:00"
        assert todo.completed_at is None

    def test_create_todo_from_dict_with_completed(self):
        """Test creating a completed Todo from dictionary."""
        data = {
            "id": 1,
            "title": "Test todo",
            "description": None,
            "status": "completed",
            "created_at": "2024-01-01 10:00:00",
            "updated_at": "2024-01-01 11:00:00",
            "completed_at": "2024-01-01 11:00:00",
        }

        todo = Todo.from_dict(data)

        assert todo.status == "completed"
        assert todo.completed_at == "2024-01-01 11:00:00"

    def test_to_dict(self):
        """Test converting Todo to dictionary."""
        todo = Todo(
            id=1,
            title="Test todo",
            description="Test description",
            status="pending",
            created_at="2024-01-01 10:00:00",
            updated_at="2024-01-01 10:00:00",
            completed_at=None,
        )

        data = todo.to_dict()

        assert data["id"] == 1
        assert data["title"] == "Test todo"
        assert data["description"] == "Test description"
        assert data["status"] == "pending"
        assert data["created_at"] == "2024-01-01 10:00:00"
        assert data["updated_at"] == "2024-01-01 10:00:00"
        assert data["completed_at"] is None

    def test_is_pending_property(self):
        """Test is_pending property."""
        todo = Todo(
            id=1,
            title="Test",
            description=None,
            status="pending",
            created_at="2024-01-01",
            updated_at="2024-01-01",
        )

        assert todo.is_pending is True
        assert todo.is_in_progress is False
        assert todo.is_completed is False

    def test_is_in_progress_property(self):
        """Test is_in_progress property."""
        todo = Todo(
            id=1,
            title="Test",
            description=None,
            status="in_progress",
            created_at="2024-01-01",
            updated_at="2024-01-01",
        )

        assert todo.is_pending is False
        assert todo.is_in_progress is True
        assert todo.is_completed is False

    def test_is_completed_property(self):
        """Test is_completed property."""
        todo = Todo(
            id=1,
            title="Test",
            description=None,
            status="completed",
            created_at="2024-01-01",
            updated_at="2024-01-01",
        )

        assert todo.is_pending is False
        assert todo.is_in_progress is False
        assert todo.is_completed is True

    def test_status_display(self):
        """Test status_display property."""
        pending = Todo(
            id=1, title="Test", description=None,
            status="pending", created_at="2024-01-01", updated_at="2024-01-01"
        )
        assert pending.status_display == "Pending"

        in_progress = Todo(
            id=1, title="Test", description=None,
            status="in_progress", created_at="2024-01-01", updated_at="2024-01-01"
        )
        assert in_progress.status_display == "In Progress"

        completed = Todo(
            id=1, title="Test", description=None,
            status="completed", created_at="2024-01-01", updated_at="2024-01-01"
        )
        assert completed.status_display == "Completed"

    def test_created_date_formatting(self):
        """Test created_date property formatting."""
        todo = Todo(
            id=1,
            title="Test",
            description=None,
            status="pending",
            created_at="2024-01-15T14:30:00",
            updated_at="2024-01-15T14:30:00",
        )

        assert todo.created_date == "2024-01-15 14:30"

    def test_created_date_invalid(self):
        """Test created_date with invalid date."""
        todo = Todo(
            id=1,
            title="Test",
            description=None,
            status="pending",
            created_at="invalid",
            updated_at="2024-01-15T14:30:00",
        )

        # Should return original string if parsing fails
        assert todo.created_date == "invalid"

    def test_updated_date_formatting(self):
        """Test updated_date property formatting."""
        todo = Todo(
            id=1,
            title="Test",
            description=None,
            status="pending",
            created_at="2024-01-15T14:30:00",
            updated_at="2024-01-15T16:45:00",
        )

        assert todo.updated_date == "2024-01-15 16:45"

    def test_updated_date_invalid(self):
        """Test updated_date with invalid date."""
        todo = Todo(
            id=1,
            title="Test",
            description=None,
            status="pending",
            created_at="2024-01-15T14:30:00",
            updated_at="invalid",
        )

        # Should return original string if parsing fails
        assert todo.updated_date == "invalid"

    def test_str_representation(self):
        """Test string representation."""
        todo = Todo(
            id=1,
            title="Test todo",
            description=None,
            status="pending",
            created_at="2024-01-01",
            updated_at="2024-01-01",
        )

        assert str(todo) == "Todo(id=1, title='Test todo', status='pending')"


class TestValidateStatus:
    """Tests for status validation."""

    def test_validate_status_valid(self):
        """Test validating valid statuses."""
        assert validate_status("pending") is True
        assert validate_status("in_progress") is True
        assert validate_status("completed") is True

    def test_validate_status_invalid(self):
        """Test validating invalid statuses."""
        assert validate_status("invalid") is False
        assert validate_status("") is False
        assert validate_status("PENDING") is False  # Case sensitive
        assert validate_status("done") is False


class TestValidateTitle:
    """Tests for title validation."""

    def test_validate_title_valid(self):
        """Test validating valid titles."""
        is_valid, error = validate_title("Valid title")
        assert is_valid is True
        assert error is None

    def test_validate_title_empty(self):
        """Test validating empty title."""
        is_valid, error = validate_title("")
        assert is_valid is False
        assert error == "Title cannot be empty"

    def test_validate_title_none(self):
        """Test validating None title."""
        is_valid, error = validate_title(None)
        assert is_valid is False
        assert error == "Title cannot be empty"

    def test_validate_title_too_long(self):
        """Test validating title that's too long."""
        long_title = "x" * 201
        is_valid, error = validate_title(long_title)
        assert is_valid is False
        assert error == "Title must be 200 characters or less"

    def test_validate_title_exactly_200_chars(self):
        """Test validating title with exactly 200 characters."""
        title = "x" * 200
        is_valid, error = validate_title(title)
        assert is_valid is True
        assert error is None


class TestValidateDescription:
    """Tests for description validation."""

    def test_validate_description_valid(self):
        """Test validating valid description."""
        is_valid, error = validate_description("Valid description")
        assert is_valid is True
        assert error is None

    def test_validate_description_none(self):
        """Test validating None description."""
        is_valid, error = validate_description(None)
        assert is_valid is True
        assert error is None

    def test_validate_description_empty(self):
        """Test validating empty description."""
        is_valid, error = validate_description("")
        assert is_valid is True
        assert error is None

    def test_validate_description_too_long(self):
        """Test validating description that's too long."""
        long_desc = "x" * 1001
        is_valid, error = validate_description(long_desc)
        assert is_valid is False
        assert error == "Description must be 1000 characters or less"

    def test_validate_description_exactly_1000_chars(self):
        """Test validating description with exactly 1000 characters."""
        desc = "x" * 1000
        is_valid, error = validate_description(desc)
        assert is_valid is True
        assert error is None
