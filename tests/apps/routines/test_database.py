"""Tests for Routines app database operations."""

from datetime import datetime, timedelta

import pytest

from organiser.apps.routines.database import RoutinesDatabase
from organiser.apps.routines.models import DEFAULT_CLEANUP_DAYS
from organiser.core.database import Database


@pytest.fixture
def routines_db(temp_db):
    """RoutinesDatabase instance with temporary database."""
    db = RoutinesDatabase(temp_db)
    yield db
    db.db.close()
    Database._instance = None


@pytest.fixture
def sample_routine(routines_db):
    """Create a sample routine with tasks."""
    routine_id = routines_db.create_routine("Morning Routine", "Daily morning tasks")

    # Add tasks in order
    task1_id = routines_db.create_task(routine_id, "Wake up", "checkbox")
    task2_id = routines_db.create_task(routine_id, "Brush teeth", "checkbox")
    task3_id = routines_db.create_task(routine_id, "Do pushups", "counter", counter_target=20)

    return {
        "routine_id": routine_id,
        "task_ids": [task1_id, task2_id, task3_id],
        "db": routines_db,
    }


@pytest.fixture
def sample_execution(sample_routine):
    """Create a sample execution with items."""
    db = sample_routine["db"]
    routine_id = sample_routine["routine_id"]

    execution_id = db.create_execution(routine_id)

    return {
        "execution_id": execution_id,
        "routine_id": routine_id,
        "task_ids": sample_routine["task_ids"],
        "db": db,
    }


# ============================================================================
# Routine CRUD Tests
# ============================================================================


class TestRoutineCRUD:
    """Tests for routine CRUD operations."""

    def test_create_routine_minimal(self, routines_db):
        """Test creating a routine with minimal fields."""
        routine_id = routines_db.create_routine("Test Routine")

        assert routine_id is not None
        assert routine_id > 0

    def test_create_routine_full(self, routines_db):
        """Test creating a routine with all fields."""
        routine_id = routines_db.create_routine(
            name="Full Routine",
            description="A complete routine",
            is_favorite=True,
        )

        routine = routines_db.get_routine(routine_id)
        assert routine is not None
        assert routine["name"] == "Full Routine"
        assert routine["description"] == "A complete routine"
        assert routine["is_favorite"]  # SQLite returns 1/0, use truthiness

    def test_get_routine_not_found(self, routines_db):
        """Test getting a non-existent routine returns None."""
        routine = routines_db.get_routine(999)
        assert routine is None

    def test_get_routine(self, routines_db):
        """Test getting a routine by ID."""
        routine_id = routines_db.create_routine("Test", "Description")
        routine = routines_db.get_routine(routine_id)

        assert routine["id"] == routine_id
        assert routine["name"] == "Test"
        assert routine["description"] == "Description"

    def test_update_routine_name(self, routines_db):
        """Test updating routine name."""
        routine_id = routines_db.create_routine("Original")

        result = routines_db.update_routine(routine_id, name="Updated")
        assert result is True

        routine = routines_db.get_routine(routine_id)
        assert routine["name"] == "Updated"

    def test_update_routine_favorite(self, routines_db):
        """Test updating routine favorite status."""
        routine_id = routines_db.create_routine("Test")

        routines_db.update_routine(routine_id, is_favorite=True)
        routine = routines_db.get_routine(routine_id)
        assert routine["is_favorite"]  # SQLite returns 1/0, use truthiness

    def test_update_routine_not_found(self, routines_db):
        """Test updating a non-existent routine returns False."""
        result = routines_db.update_routine(999, name="Test")
        assert result is False

    def test_delete_routine(self, routines_db):
        """Test deleting a routine."""
        routine_id = routines_db.create_routine("To Delete")

        result = routines_db.delete_routine(routine_id)
        assert result is True

        routine = routines_db.get_routine(routine_id)
        assert routine is None

    def test_delete_routine_not_found(self, routines_db):
        """Test deleting a non-existent routine returns False."""
        result = routines_db.delete_routine(999)
        assert result is False

    def test_delete_routine_cascades_tasks(self, sample_routine):
        """Test deleting a routine also deletes its tasks."""
        db = sample_routine["db"]
        routine_id = sample_routine["routine_id"]

        db.delete_routine(routine_id)

        # Tasks should be deleted
        tasks = db.get_tasks_by_routine(routine_id)
        assert len(tasks) == 0

    def test_get_all_routines_empty(self, routines_db):
        """Test getting all routines when none exist."""
        routines = routines_db.get_all_routines()
        assert routines == []

    def test_get_all_routines(self, routines_db):
        """Test getting all routines."""
        routines_db.create_routine("Routine 1")
        routines_db.create_routine("Routine 2")
        routines_db.create_routine("Routine 3")

        routines = routines_db.get_all_routines()
        assert len(routines) == 3

    def test_get_all_routines_favorites_first(self, routines_db):
        """Test that favorites are listed first."""
        routines_db.create_routine("B Regular", is_favorite=False)
        routines_db.create_routine("A Favorite", is_favorite=True)
        routines_db.create_routine("C Regular", is_favorite=False)

        routines = routines_db.get_all_routines()
        assert routines[0]["name"] == "A Favorite"
        assert routines[0]["is_favorite"]  # SQLite returns 1/0, use truthiness

    def test_toggle_favorite(self, routines_db):
        """Test toggling favorite status."""
        routine_id = routines_db.create_routine("Test")

        # Toggle on
        result = routines_db.toggle_favorite(routine_id)
        assert result is True
        routine = routines_db.get_routine(routine_id)
        assert routine["is_favorite"]  # SQLite returns 1/0, use truthiness

        # Toggle off
        result = routines_db.toggle_favorite(routine_id)
        assert result is True
        routine = routines_db.get_routine(routine_id)
        assert not routine["is_favorite"]  # SQLite returns 1/0, use truthiness


# ============================================================================
# Task CRUD Tests
# ============================================================================


class TestTaskCRUD:
    """Tests for task CRUD operations."""

    def test_create_task_checkbox(self, routines_db):
        """Test creating a checkbox task."""
        routine_id = routines_db.create_routine("Test")
        task_id = routines_db.create_task(routine_id, "Checkbox Task", "checkbox")

        task = routines_db.get_task(task_id)
        assert task is not None
        assert task["name"] == "Checkbox Task"
        assert task["type"] == "checkbox"
        assert task["counter_target"] == 1

    def test_create_task_counter(self, routines_db):
        """Test creating a counter task."""
        routine_id = routines_db.create_routine("Test")
        task_id = routines_db.create_task(
            routine_id, "Counter Task", "counter", counter_target=10
        )

        task = routines_db.get_task(task_id)
        assert task["type"] == "counter"
        assert task["counter_target"] == 10

    def test_create_task_auto_order(self, routines_db):
        """Test that tasks are automatically ordered."""
        routine_id = routines_db.create_routine("Test")

        task1_id = routines_db.create_task(routine_id, "First", "checkbox")
        task2_id = routines_db.create_task(routine_id, "Second", "checkbox")
        task3_id = routines_db.create_task(routine_id, "Third", "checkbox")

        task1 = routines_db.get_task(task1_id)
        task2 = routines_db.get_task(task2_id)
        task3 = routines_db.get_task(task3_id)

        assert task1["task_order"] == 0
        assert task2["task_order"] == 1
        assert task3["task_order"] == 2

    def test_get_task_not_found(self, routines_db):
        """Test getting a non-existent task returns None."""
        task = routines_db.get_task(999)
        assert task is None

    def test_update_task(self, routines_db):
        """Test updating a task."""
        routine_id = routines_db.create_routine("Test")
        task_id = routines_db.create_task(routine_id, "Original", "checkbox")

        result = routines_db.update_task(task_id, name="Updated", type="counter", counter_target=5)
        assert result is True

        task = routines_db.get_task(task_id)
        assert task["name"] == "Updated"
        assert task["type"] == "counter"
        assert task["counter_target"] == 5

    def test_delete_task(self, routines_db):
        """Test deleting a task."""
        routine_id = routines_db.create_routine("Test")
        task_id = routines_db.create_task(routine_id, "To Delete", "checkbox")

        result = routines_db.delete_task(task_id)
        assert result is True

        task = routines_db.get_task(task_id)
        assert task is None

    def test_get_tasks_by_routine_ordered(self, sample_routine):
        """Test getting tasks by routine in order."""
        db = sample_routine["db"]
        routine_id = sample_routine["routine_id"]

        tasks = db.get_tasks_by_routine(routine_id)
        assert len(tasks) == 3
        assert tasks[0]["name"] == "Wake up"
        assert tasks[1]["name"] == "Brush teeth"
        assert tasks[2]["name"] == "Do pushups"

    def test_reorder_task_move_down(self, sample_routine):
        """Test moving a task down in order."""
        db = sample_routine["db"]
        routine_id = sample_routine["routine_id"]
        task_ids = sample_routine["task_ids"]

        # Move first task to position 2 (0-indexed)
        result = db.reorder_task(task_ids[0], 2)
        assert result is True

        tasks = db.get_tasks_by_routine(routine_id)
        assert tasks[0]["name"] == "Brush teeth"
        assert tasks[1]["name"] == "Do pushups"
        assert tasks[2]["name"] == "Wake up"

    def test_reorder_task_move_up(self, sample_routine):
        """Test moving a task up in order."""
        db = sample_routine["db"]
        routine_id = sample_routine["routine_id"]
        task_ids = sample_routine["task_ids"]

        # Move last task to position 0
        result = db.reorder_task(task_ids[2], 0)
        assert result is True

        tasks = db.get_tasks_by_routine(routine_id)
        assert tasks[0]["name"] == "Do pushups"
        assert tasks[1]["name"] == "Wake up"
        assert tasks[2]["name"] == "Brush teeth"


# ============================================================================
# Execution CRUD Tests
# ============================================================================


class TestExecutionCRUD:
    """Tests for execution CRUD operations."""

    def test_create_execution_default_name(self, sample_routine):
        """Test creating an execution with default name."""
        db = sample_routine["db"]
        routine_id = sample_routine["routine_id"]

        execution_id = db.create_execution(routine_id)
        execution = db.get_execution(execution_id)

        assert execution is not None
        assert execution["routine_id"] == routine_id
        # Default name should be timestamp format (YYMMDD-HH:MM)
        assert len(execution["name"]) == 12  # e.g., "260105-09:30" (12 chars)

    def test_create_execution_custom_name(self, sample_routine):
        """Test creating an execution with custom name."""
        db = sample_routine["db"]
        routine_id = sample_routine["routine_id"]

        execution_id = db.create_execution(routine_id, name="Custom Name")
        execution = db.get_execution(execution_id)

        assert execution["name"] == "Custom Name"

    def test_create_execution_creates_items(self, sample_routine):
        """Test that creating an execution creates items for all tasks."""
        db = sample_routine["db"]
        routine_id = sample_routine["routine_id"]

        execution_id = db.create_execution(routine_id)
        items = db.get_execution_items(execution_id)

        assert len(items) == 3  # 3 tasks in sample_routine
        for item in items:
            assert item["status"] == "pending"

    def test_get_execution_not_found(self, routines_db):
        """Test getting a non-existent execution returns None."""
        execution = routines_db.get_execution(999)
        assert execution is None

    def test_update_execution_name(self, sample_execution):
        """Test renaming an execution."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        result = db.update_execution(execution_id, name="Renamed")
        assert result is True

        execution = db.get_execution(execution_id)
        assert execution["name"] == "Renamed"

    def test_update_execution_lock(self, sample_execution):
        """Test locking an execution."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        db.update_execution(execution_id, is_locked=True)
        execution = db.get_execution(execution_id)
        assert execution["is_locked"]  # SQLite returns 1/0, use truthiness

    def test_delete_execution_unlocked(self, sample_execution):
        """Test deleting an unlocked execution."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        result = db.delete_execution(execution_id)
        assert result is True

        execution = db.get_execution(execution_id)
        assert execution is None

    def test_delete_execution_locked_fails(self, sample_execution):
        """Test that deleting a locked execution fails."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        db.update_execution(execution_id, is_locked=True)
        result = db.delete_execution(execution_id)
        assert result is False

        # Execution should still exist
        execution = db.get_execution(execution_id)
        assert execution is not None

    def test_delete_execution_locked_force(self, sample_execution):
        """Test force deleting a locked execution."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        db.update_execution(execution_id, is_locked=True)
        result = db.delete_execution(execution_id, force=True)
        assert result is True

        execution = db.get_execution(execution_id)
        assert execution is None

    def test_complete_execution(self, sample_execution):
        """Test marking an execution as complete."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        result = db.complete_execution(execution_id)
        assert result is True

        execution = db.get_execution(execution_id)
        assert execution["completed_at"] is not None

    def test_get_active_executions_empty(self, routines_db):
        """Test getting active executions when none exist."""
        executions = routines_db.get_active_executions()
        assert executions == []

    def test_get_active_executions(self, sample_execution):
        """Test getting active executions."""
        db = sample_execution["db"]

        executions = db.get_active_executions()
        assert len(executions) == 1
        assert executions[0]["routine_name"] is not None

    def test_get_active_executions_excludes_completed(self, sample_execution):
        """Test that completed executions are not returned as active."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        db.complete_execution(execution_id)

        executions = db.get_active_executions()
        assert len(executions) == 0

    def test_get_execution_history(self, sample_routine):
        """Test getting execution history for a routine."""
        db = sample_routine["db"]
        routine_id = sample_routine["routine_id"]

        # Create multiple executions
        exec1 = db.create_execution(routine_id, name="First")
        exec2 = db.create_execution(routine_id, name="Second")
        exec3 = db.create_execution(routine_id, name="Third")

        db.complete_execution(exec1)
        db.complete_execution(exec2)
        # exec3 is still active

        history = db.get_execution_history(routine_id)
        assert len(history) == 3

    def test_get_active_execution_count(self, sample_routine):
        """Test counting active executions for a routine."""
        db = sample_routine["db"]
        routine_id = sample_routine["routine_id"]

        assert db.get_active_execution_count(routine_id) == 0

        db.create_execution(routine_id)
        assert db.get_active_execution_count(routine_id) == 1

        db.create_execution(routine_id)
        assert db.get_active_execution_count(routine_id) == 2


# ============================================================================
# Execution Item Tests
# ============================================================================


class TestExecutionItemCRUD:
    """Tests for execution item operations."""

    def test_get_execution_items_with_task_info(self, sample_execution):
        """Test that execution items include task info."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        items = db.get_execution_items(execution_id)
        assert len(items) == 3

        # Check task info is joined
        for item in items:
            assert item["task_name"] is not None
            assert item["task_type"] is not None
            assert item["task_order"] is not None

    def test_get_execution_items_ordered(self, sample_execution):
        """Test that execution items are ordered by task_order."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        items = db.get_execution_items(execution_id)
        assert items[0]["task_name"] == "Wake up"
        assert items[1]["task_name"] == "Brush teeth"
        assert items[2]["task_name"] == "Do pushups"

    def test_update_item_status_to_done(self, sample_execution):
        """Test updating item status to done."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        items = db.get_execution_items(execution_id)
        item_id = items[0]["id"]

        result = db.update_item_status(item_id, "done")
        assert result is True

        items = db.get_execution_items(execution_id)
        assert items[0]["status"] == "done"

    def test_update_item_status_to_skipped(self, sample_execution):
        """Test updating item status to skipped."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        items = db.get_execution_items(execution_id)
        item_id = items[0]["id"]

        db.update_item_status(item_id, "skipped")

        items = db.get_execution_items(execution_id)
        assert items[0]["status"] == "skipped"

    def test_update_item_counter(self, sample_execution):
        """Test updating counter value."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        items = db.get_execution_items(execution_id)
        # Third item is the counter task
        counter_item_id = items[2]["id"]

        result = db.update_item_counter(counter_item_id, 10)
        assert result is True

        items = db.get_execution_items(execution_id)
        assert items[2]["counter_value"] == 10

    def test_increment_counter(self, sample_execution):
        """Test incrementing counter."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        items = db.get_execution_items(execution_id)
        counter_item_id = items[2]["id"]

        db.increment_counter(counter_item_id)
        db.increment_counter(counter_item_id)
        db.increment_counter(counter_item_id)

        items = db.get_execution_items(execution_id)
        assert items[2]["counter_value"] == 3

    def test_decrement_counter(self, sample_execution):
        """Test decrementing counter."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        items = db.get_execution_items(execution_id)
        counter_item_id = items[2]["id"]

        # Set to 5
        db.update_item_counter(counter_item_id, 5)

        db.decrement_counter(counter_item_id)
        db.decrement_counter(counter_item_id)

        items = db.get_execution_items(execution_id)
        assert items[2]["counter_value"] == 3

    def test_decrement_counter_floor_at_zero(self, sample_execution):
        """Test that decrement doesn't go below zero."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        items = db.get_execution_items(execution_id)
        counter_item_id = items[2]["id"]

        # Try to decrement from 0
        db.decrement_counter(counter_item_id)

        items = db.get_execution_items(execution_id)
        assert items[2]["counter_value"] == 0


# ============================================================================
# Bulk Cleanup Tests
# ============================================================================


class TestBulkCleanup:
    """Tests for bulk cleanup operations."""

    def test_cleanup_old_executions_empty(self, routines_db):
        """Test cleanup with no executions."""
        count = routines_db.cleanup_old_executions()
        assert count == 0

    def test_cleanup_old_executions_none_old(self, sample_execution):
        """Test cleanup when no executions are old enough."""
        db = sample_execution["db"]

        count = db.cleanup_old_executions()
        assert count == 0

        # Execution should still exist
        execution = db.get_execution(sample_execution["execution_id"])
        assert execution is not None

    def test_cleanup_old_executions_deletes_old(self, sample_routine):
        """Test that old unlocked executions are deleted."""
        db = sample_routine["db"]
        routine_id = sample_routine["routine_id"]

        # Create an execution
        execution_id = db.create_execution(routine_id)

        # Manually set started_at to be old
        old_date = datetime.now() - timedelta(days=DEFAULT_CLEANUP_DAYS + 1)
        with db.db.transaction() as conn:
            conn.execute(
                "UPDATE routine_executions SET started_at = ? WHERE id = ?",
                (old_date.isoformat(), execution_id),
            )

        count = db.cleanup_old_executions()
        assert count == 1

        execution = db.get_execution(execution_id)
        assert execution is None

    def test_cleanup_preserves_locked(self, sample_routine):
        """Test that locked executions are preserved even if old."""
        db = sample_routine["db"]
        routine_id = sample_routine["routine_id"]

        # Create and lock an execution
        execution_id = db.create_execution(routine_id)
        db.update_execution(execution_id, is_locked=True)

        # Make it old
        old_date = datetime.now() - timedelta(days=DEFAULT_CLEANUP_DAYS + 1)
        with db.db.transaction() as conn:
            conn.execute(
                "UPDATE routine_executions SET started_at = ? WHERE id = ?",
                (old_date.isoformat(), execution_id),
            )

        count = db.cleanup_old_executions()
        assert count == 0

        # Execution should still exist
        execution = db.get_execution(execution_id)
        assert execution is not None

    def test_cleanup_custom_days(self, sample_routine):
        """Test cleanup with custom days threshold."""
        db = sample_routine["db"]
        routine_id = sample_routine["routine_id"]

        execution_id = db.create_execution(routine_id)

        # Set to 10 days old
        old_date = datetime.now() - timedelta(days=10)
        with db.db.transaction() as conn:
            conn.execute(
                "UPDATE routine_executions SET started_at = ? WHERE id = ?",
                (old_date.isoformat(), execution_id),
            )

        # Default 30 days - should not delete
        count = db.cleanup_old_executions(days=30)
        assert count == 0

        # 7 days - should delete
        count = db.cleanup_old_executions(days=7)
        assert count == 1


# ============================================================================
# Query Tests
# ============================================================================


class TestQueries:
    """Tests for complex query operations."""

    def test_get_routines_with_stats(self, sample_routine):
        """Test getting routines with task count and active execution count."""
        db = sample_routine["db"]
        routine_id = sample_routine["routine_id"]

        # Create some executions
        db.create_execution(routine_id)
        db.create_execution(routine_id)

        routines = db.get_all_routines()
        assert len(routines) == 1

        routine = routines[0]
        assert routine["task_count"] == 3
        assert routine["active_execution_count"] == 2

    def test_get_execution_with_progress(self, sample_execution):
        """Test that execution queries include progress percentage."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        # Mark some items as done
        items = db.get_execution_items(execution_id)
        db.update_item_status(items[0]["id"], "done")
        db.update_item_status(items[1]["id"], "done")

        executions = db.get_active_executions()
        # 2 done out of 3 = 66.67%
        assert executions[0]["progress_percent"] == pytest.approx(66.67, rel=0.01)

    def test_get_execution_progress_with_skipped(self, sample_execution):
        """Test progress calculation excludes skipped items."""
        db = sample_execution["db"]
        execution_id = sample_execution["execution_id"]

        items = db.get_execution_items(execution_id)
        db.update_item_status(items[0]["id"], "done")
        db.update_item_status(items[1]["id"], "skipped")
        # Third item is pending

        executions = db.get_active_executions()
        # 1 done, 1 skipped, 1 pending
        # Progress = 1 / (3 - 1) = 50%
        assert executions[0]["progress_percent"] == pytest.approx(50.0, rel=0.01)
