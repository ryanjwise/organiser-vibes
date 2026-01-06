"""Tests for Routines app models."""

import pytest

from organiser.apps.routines.models import (
    Routine,
    Task,
    Execution,
    ExecutionItem,
    validate_routine_name,
    validate_task_name,
    validate_counter_target,
    calculate_progress,
)


class TestRoutine:
    """Tests for the Routine model."""

    def test_from_dict(self):
        """Test creating a Routine from a dictionary."""
        data = {
            "id": 1,
            "name": "Morning Routine",
            "description": "Daily morning tasks",
            "is_favorite": True,
            "created_at": "2025-01-05 09:00:00",
            "updated_at": "2025-01-05 09:00:00",
        }
        routine = Routine.from_dict(data)

        assert routine.id == 1
        assert routine.name == "Morning Routine"
        assert routine.description == "Daily morning tasks"
        assert routine.is_favorite is True
        assert routine.created_at == "2025-01-05 09:00:00"

    def test_from_dict_minimal(self):
        """Test creating a Routine with minimal data."""
        data = {
            "id": 1,
            "name": "Simple",
            "created_at": "2025-01-05 09:00:00",
            "updated_at": "2025-01-05 09:00:00",
        }
        routine = Routine.from_dict(data)

        assert routine.id == 1
        assert routine.name == "Simple"
        assert routine.description is None
        assert routine.is_favorite is False

    def test_to_dict(self):
        """Test converting a Routine to a dictionary."""
        routine = Routine(
            id=1,
            name="Test",
            description="Desc",
            is_favorite=True,
            created_at="2025-01-05",
            updated_at="2025-01-05",
        )
        data = routine.to_dict()

        assert data["id"] == 1
        assert data["name"] == "Test"
        assert data["description"] == "Desc"
        assert data["is_favorite"] is True


class TestTask:
    """Tests for the Task model."""

    def test_from_dict_checkbox(self):
        """Test creating a checkbox Task from a dictionary."""
        data = {
            "id": 1,
            "routine_id": 1,
            "name": "Brush teeth",
            "type": "checkbox",
            "task_order": 0,
            "counter_target": 1,
            "created_at": "2025-01-05",
            "updated_at": "2025-01-05",
        }
        task = Task.from_dict(data)

        assert task.id == 1
        assert task.routine_id == 1
        assert task.name == "Brush teeth"
        assert task.type == "checkbox"
        assert task.is_checkbox is True
        assert task.is_counter is False

    def test_from_dict_counter(self):
        """Test creating a counter Task from a dictionary."""
        data = {
            "id": 2,
            "routine_id": 1,
            "name": "Do pushups",
            "type": "counter",
            "task_order": 1,
            "counter_target": 20,
            "created_at": "2025-01-05",
            "updated_at": "2025-01-05",
        }
        task = Task.from_dict(data)

        assert task.id == 2
        assert task.type == "counter"
        assert task.counter_target == 20
        assert task.is_checkbox is False
        assert task.is_counter is True

    def test_to_dict(self):
        """Test converting a Task to a dictionary."""
        task = Task(
            id=1,
            routine_id=1,
            name="Test",
            type="checkbox",
            task_order=0,
            counter_target=1,
            created_at="2025-01-05",
            updated_at="2025-01-05",
        )
        data = task.to_dict()

        assert data["id"] == 1
        assert data["routine_id"] == 1
        assert data["name"] == "Test"
        assert data["type"] == "checkbox"
        assert data["task_order"] == 0


class TestExecution:
    """Tests for the Execution model."""

    def test_from_dict(self):
        """Test creating an Execution from a dictionary."""
        data = {
            "id": 1,
            "routine_id": 1,
            "name": "250105-09:30",
            "is_locked": False,
            "started_at": "2025-01-05 09:30:00",
            "completed_at": None,
            "created_at": "2025-01-05 09:30:00",
            "updated_at": "2025-01-05 09:30:00",
        }
        execution = Execution.from_dict(data)

        assert execution.id == 1
        assert execution.routine_id == 1
        assert execution.name == "250105-09:30"
        assert execution.is_locked is False
        assert execution.is_complete is False

    def test_from_dict_completed(self):
        """Test creating a completed Execution."""
        data = {
            "id": 1,
            "routine_id": 1,
            "name": "250105-09:30",
            "is_locked": True,
            "started_at": "2025-01-05 09:30:00",
            "completed_at": "2025-01-05 10:00:00",
            "created_at": "2025-01-05 09:30:00",
            "updated_at": "2025-01-05 10:00:00",
        }
        execution = Execution.from_dict(data)

        assert execution.is_complete is True
        assert execution.is_locked is True

    def test_from_dict_with_progress(self):
        """Test creating an Execution with computed progress."""
        data = {
            "id": 1,
            "routine_id": 1,
            "name": "250105-09:30",
            "is_locked": False,
            "started_at": "2025-01-05 09:30:00",
            "completed_at": None,
            "created_at": "2025-01-05",
            "updated_at": "2025-01-05",
            "progress_percent": 75.0,
            "routine_name": "Morning Routine",
        }
        execution = Execution.from_dict(data)

        assert execution.progress_percent == 75.0
        assert execution.routine_name == "Morning Routine"

    def test_display_date(self):
        """Test the display_date property."""
        execution = Execution(
            id=1,
            routine_id=1,
            name="Test",
            is_locked=False,
            started_at="2025-01-05 09:30:00",
            completed_at=None,
            created_at="2025-01-05",
            updated_at="2025-01-05",
        )
        assert execution.display_date == "250105-09:30"

    def test_to_dict(self):
        """Test converting an Execution to a dictionary."""
        execution = Execution(
            id=1,
            routine_id=1,
            name="Test",
            is_locked=True,
            started_at="2025-01-05",
            completed_at=None,
            created_at="2025-01-05",
            updated_at="2025-01-05",
        )
        data = execution.to_dict()

        assert data["id"] == 1
        assert data["is_locked"] is True


class TestExecutionItem:
    """Tests for the ExecutionItem model."""

    def test_from_dict(self):
        """Test creating an ExecutionItem from a dictionary."""
        data = {
            "id": 1,
            "execution_id": 1,
            "task_id": 1,
            "status": "pending",
            "counter_value": 0,
            "updated_at": "2025-01-05",
        }
        item = ExecutionItem.from_dict(data)

        assert item.id == 1
        assert item.execution_id == 1
        assert item.task_id == 1
        assert item.status == "pending"
        assert item.is_pending is True
        assert item.is_done is False
        assert item.is_skipped is False

    def test_from_dict_with_task_info(self):
        """Test creating an ExecutionItem with joined task info."""
        data = {
            "id": 1,
            "execution_id": 1,
            "task_id": 1,
            "status": "done",
            "counter_value": 5,
            "updated_at": "2025-01-05",
            "task_name": "Do pushups",
            "task_type": "counter",
            "counter_target": 10,
            "task_order": 0,
        }
        item = ExecutionItem.from_dict(data)

        assert item.task_name == "Do pushups"
        assert item.task_type == "counter"
        assert item.counter_target == 10
        assert item.is_done is True

    def test_status_properties(self):
        """Test status property checks."""
        pending = ExecutionItem(
            id=1, execution_id=1, task_id=1, status="pending",
            counter_value=0, updated_at="2025-01-05"
        )
        done = ExecutionItem(
            id=2, execution_id=1, task_id=2, status="done",
            counter_value=0, updated_at="2025-01-05"
        )
        skipped = ExecutionItem(
            id=3, execution_id=1, task_id=3, status="skipped",
            counter_value=0, updated_at="2025-01-05"
        )

        assert pending.is_pending is True
        assert pending.is_done is False
        assert pending.is_skipped is False

        assert done.is_pending is False
        assert done.is_done is True
        assert done.is_skipped is False

        assert skipped.is_pending is False
        assert skipped.is_done is False
        assert skipped.is_skipped is True

    def test_progress_display_counter(self):
        """Test progress_display for counter tasks."""
        item = ExecutionItem(
            id=1, execution_id=1, task_id=1, status="pending",
            counter_value=3, updated_at="2025-01-05",
            task_type="counter", counter_target=10
        )
        assert item.progress_display == "3/10"

    def test_progress_display_checkbox(self):
        """Test progress_display for checkbox tasks (empty)."""
        item = ExecutionItem(
            id=1, execution_id=1, task_id=1, status="pending",
            counter_value=0, updated_at="2025-01-05",
            task_type="checkbox"
        )
        assert item.progress_display == ""

    def test_to_dict(self):
        """Test converting an ExecutionItem to a dictionary."""
        item = ExecutionItem(
            id=1, execution_id=1, task_id=1, status="done",
            counter_value=5, updated_at="2025-01-05"
        )
        data = item.to_dict()

        assert data["id"] == 1
        assert data["status"] == "done"
        assert data["counter_value"] == 5


class TestValidateRoutineName:
    """Tests for routine name validation."""

    def test_valid_name(self):
        """Test valid routine names."""
        valid, error = validate_routine_name("Morning Routine")
        assert valid is True
        assert error is None

    def test_empty_name(self):
        """Test empty name is invalid."""
        valid, error = validate_routine_name("")
        assert valid is False
        assert "required" in error.lower()

    def test_whitespace_only(self):
        """Test whitespace-only name is invalid."""
        valid, error = validate_routine_name("   ")
        assert valid is False
        assert "required" in error.lower()

    def test_too_long(self):
        """Test name over 100 characters is invalid."""
        valid, error = validate_routine_name("x" * 101)
        assert valid is False
        assert "100" in error


class TestValidateTaskName:
    """Tests for task name validation."""

    def test_valid_name(self):
        """Test valid task names."""
        valid, error = validate_task_name("Brush teeth")
        assert valid is True
        assert error is None

    def test_empty_name(self):
        """Test empty name is invalid."""
        valid, error = validate_task_name("")
        assert valid is False
        assert "required" in error.lower()

    def test_too_long(self):
        """Test name over 200 characters is invalid."""
        valid, error = validate_task_name("x" * 201)
        assert valid is False
        assert "200" in error


class TestValidateCounterTarget:
    """Tests for counter target validation."""

    def test_valid_target(self):
        """Test valid counter targets."""
        valid, error = validate_counter_target(1)
        assert valid is True
        assert error is None

        valid, error = validate_counter_target(100)
        assert valid is True

    def test_zero_invalid(self):
        """Test zero is invalid."""
        valid, error = validate_counter_target(0)
        assert valid is False
        assert "at least 1" in error.lower()

    def test_negative_invalid(self):
        """Test negative is invalid."""
        valid, error = validate_counter_target(-5)
        assert valid is False

    def test_too_large(self):
        """Test over 1000 is invalid."""
        valid, error = validate_counter_target(1001)
        assert valid is False
        assert "1000" in error


class TestCalculateProgress:
    """Tests for progress calculation."""

    def test_empty_list(self):
        """Test empty list returns 100%."""
        assert calculate_progress([]) == 100.0

    def test_all_done(self):
        """Test all done returns 100%."""
        items = [
            ExecutionItem(id=1, execution_id=1, task_id=1, status="done",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=2, execution_id=1, task_id=2, status="done",
                         counter_value=0, updated_at="2025-01-05"),
        ]
        assert calculate_progress(items) == 100.0

    def test_all_pending(self):
        """Test all pending returns 0%."""
        items = [
            ExecutionItem(id=1, execution_id=1, task_id=1, status="pending",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=2, execution_id=1, task_id=2, status="pending",
                         counter_value=0, updated_at="2025-01-05"),
        ]
        assert calculate_progress(items) == 0.0

    def test_mixed_without_skipped(self):
        """Test mixed done/pending calculates correctly."""
        items = [
            ExecutionItem(id=1, execution_id=1, task_id=1, status="done",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=2, execution_id=1, task_id=2, status="pending",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=3, execution_id=1, task_id=3, status="done",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=4, execution_id=1, task_id=4, status="pending",
                         counter_value=0, updated_at="2025-01-05"),
        ]
        # 2 done out of 4 = 50%
        assert calculate_progress(items) == 50.0

    def test_skipped_excluded_from_denominator(self):
        """Test skipped items are excluded from calculation."""
        items = [
            ExecutionItem(id=1, execution_id=1, task_id=1, status="done",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=2, execution_id=1, task_id=2, status="skipped",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=3, execution_id=1, task_id=3, status="pending",
                         counter_value=0, updated_at="2025-01-05"),
        ]
        # 1 done, 1 skipped (excluded), 1 pending
        # Progress = 1 / (3 - 1) = 1/2 = 50%
        assert calculate_progress(items) == 50.0

    def test_all_skipped_returns_100(self):
        """Test all skipped returns 100% (nothing to do)."""
        items = [
            ExecutionItem(id=1, execution_id=1, task_id=1, status="skipped",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=2, execution_id=1, task_id=2, status="skipped",
                         counter_value=0, updated_at="2025-01-05"),
        ]
        assert calculate_progress(items) == 100.0

    def test_done_and_skipped_is_complete(self):
        """Test done + skipped = 100% complete."""
        items = [
            ExecutionItem(id=1, execution_id=1, task_id=1, status="done",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=2, execution_id=1, task_id=2, status="done",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=3, execution_id=1, task_id=3, status="skipped",
                         counter_value=0, updated_at="2025-01-05"),
        ]
        # 2 done, 1 skipped. Progress = 2 / (3-1) = 2/2 = 100%
        assert calculate_progress(items) == 100.0

    def test_complex_scenario(self):
        """Test a complex realistic scenario."""
        items = [
            ExecutionItem(id=1, execution_id=1, task_id=1, status="done",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=2, execution_id=1, task_id=2, status="done",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=3, execution_id=1, task_id=3, status="done",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=4, execution_id=1, task_id=4, status="skipped",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=5, execution_id=1, task_id=5, status="skipped",
                         counter_value=0, updated_at="2025-01-05"),
            ExecutionItem(id=6, execution_id=1, task_id=6, status="pending",
                         counter_value=0, updated_at="2025-01-05"),
        ]
        # 3 done, 2 skipped, 1 pending
        # Progress = 3 / (6 - 2) = 3/4 = 75%
        assert calculate_progress(items) == 75.0
