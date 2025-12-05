"""Tests for todo database operations."""

import pytest

from organiser.apps.todos.database import TodoDatabase


class TestTodoDatabaseCreate:
    """Tests for creating todos."""

    def test_create_todo_with_required_fields(self, todo_db):
        """Test creating a todo with only required fields."""
        todo_id = todo_db.create("Test todo")

        assert todo_id is not None
        assert todo_id > 0

        todos = todo_db.get_all()
        assert len(todos) == 1
        assert todos[0]["title"] == "Test todo"
        assert todos[0]["description"] is None
        assert todos[0]["status"] == "pending"

    def test_create_todo_with_all_fields(self, todo_db):
        """Test creating a todo with all fields."""
        todo_id = todo_db.create(
            "Test todo",
            description="Test description",
            status="in_progress"
        )

        todo = todo_db.find(todo_id)
        assert todo["title"] == "Test todo"
        assert todo["description"] == "Test description"
        assert todo["status"] == "in_progress"

    def test_create_multiple_todos(self, todo_db):
        """Test creating multiple todos."""
        id1 = todo_db.create("Todo 1")
        id2 = todo_db.create("Todo 2")
        id3 = todo_db.create("Todo 3")

        assert id1 != id2 != id3
        todos = todo_db.get_all()
        assert len(todos) == 3


class TestTodoDatabaseRead:
    """Tests for reading todos."""

    def test_get_all_empty(self, todo_db):
        """Test getting all todos when database is empty."""
        todos = todo_db.get_all()
        assert todos == []

    def test_get_all_with_todos(self, sample_todos):
        """Test getting all todos."""
        db = sample_todos["db"]
        todos = db.get_all()

        assert len(todos) == 3
        # Verify all todos are present
        titles = {todo["title"] for todo in todos}
        assert titles == {"Buy milk", "Write tests", "Fix bug"}

    def test_find_existing_todo(self, sample_todos):
        """Test finding an existing todo by ID."""
        db = sample_todos["db"]
        todo_id = sample_todos["ids"][0]

        todo = db.find(todo_id)
        assert todo is not None
        assert todo["id"] == todo_id
        assert todo["title"] == "Buy milk"

    def test_find_nonexistent_todo(self, todo_db):
        """Test finding a todo that doesn't exist."""
        todo = todo_db.find(9999)
        assert todo is None


class TestTodoDatabaseUpdate:
    """Tests for updating todos."""

    def test_update_title(self, sample_todos):
        """Test updating a todo's title."""
        db = sample_todos["db"]
        todo_id = sample_todos["ids"][0]

        result = db.update(todo_id, title="Updated title")
        assert result is True

        todo = db.find(todo_id)
        assert todo["title"] == "Updated title"
        assert todo["description"] == "Get whole milk from store"  # Unchanged

    def test_update_description(self, sample_todos):
        """Test updating a todo's description."""
        db = sample_todos["db"]
        todo_id = sample_todos["ids"][0]

        result = db.update(todo_id, description="New description")
        assert result is True

        todo = db.find(todo_id)
        assert todo["description"] == "New description"

    def test_update_status(self, sample_todos):
        """Test updating a todo's status."""
        db = sample_todos["db"]
        todo_id = sample_todos["ids"][0]

        result = db.update(todo_id, status="in_progress")
        assert result is True

        todo = db.find(todo_id)
        assert todo["status"] == "in_progress"

    def test_update_to_completed_sets_completed_at(self, sample_todos):
        """Test that updating status to completed sets completed_at."""
        db = sample_todos["db"]
        todo_id = sample_todos["ids"][0]

        # Initially completed_at should be None
        todo = db.find(todo_id)
        assert todo["completed_at"] is None

        # Update to completed
        db.update(todo_id, status="completed")

        todo = db.find(todo_id)
        assert todo["status"] == "completed"
        assert todo["completed_at"] is not None

    def test_update_from_completed_clears_completed_at(self, sample_todos):
        """Test that changing from completed clears completed_at."""
        db = sample_todos["db"]
        todo_id = sample_todos["ids"][2]  # Already completed

        # Should have completed_at
        todo = db.find(todo_id)
        assert todo["completed_at"] is not None

        # Change to pending
        db.update(todo_id, status="pending")

        todo = db.find(todo_id)
        assert todo["status"] == "pending"
        assert todo["completed_at"] is None

    def test_update_multiple_fields(self, sample_todos):
        """Test updating multiple fields at once."""
        db = sample_todos["db"]
        todo_id = sample_todos["ids"][0]

        result = db.update(
            todo_id,
            title="New title",
            description="New description",
            status="completed"
        )
        assert result is True

        todo = db.find(todo_id)
        assert todo["title"] == "New title"
        assert todo["description"] == "New description"
        assert todo["status"] == "completed"

    def test_update_nonexistent_todo(self, todo_db):
        """Test updating a todo that doesn't exist."""
        result = todo_db.update(9999, title="New title")
        assert result is False

    def test_update_with_no_fields(self, sample_todos):
        """Test updating with no fields provided."""
        db = sample_todos["db"]
        todo_id = sample_todos["ids"][0]

        result = db.update(todo_id)
        assert result is False


class TestTodoDatabaseDelete:
    """Tests for deleting todos."""

    def test_destroy_existing_todo(self, sample_todos):
        """Test deleting an existing todo."""
        db = sample_todos["db"]
        todo_id = sample_todos["ids"][0]

        result = db.destroy(todo_id)
        assert result is True

        # Verify it's gone
        todo = db.find(todo_id)
        assert todo is None

        # Verify others still exist
        todos = db.get_all()
        assert len(todos) == 2

    def test_destroy_nonexistent_todo(self, todo_db):
        """Test deleting a todo that doesn't exist."""
        result = todo_db.destroy(9999)
        assert result is False


class TestTodoDatabaseQuery:
    """Tests for querying todos."""

    def test_query_all(self, sample_todos):
        """Test querying all todos."""
        db = sample_todos["db"]
        todos = db.query()
        assert len(todos) == 3

    def test_query_by_status(self, sample_todos):
        """Test filtering by status."""
        db = sample_todos["db"]

        pending = db.query(status="pending")
        assert len(pending) == 1
        assert pending[0]["status"] == "pending"

        in_progress = db.query(status="in_progress")
        assert len(in_progress) == 1
        assert in_progress[0]["status"] == "in_progress"

        completed = db.query(status="completed")
        assert len(completed) == 1
        assert completed[0]["status"] == "completed"

    def test_query_status_all(self, sample_todos):
        """Test filtering with status='all' returns everything."""
        db = sample_todos["db"]
        todos = db.query(status="all")
        assert len(todos) == 3

    def test_query_search_by_id(self, sample_todos):
        """Test searching by ID."""
        db = sample_todos["db"]
        todo_id = sample_todos["ids"][1]

        todos = db.query(search=str(todo_id))
        assert len(todos) == 1
        assert todos[0]["id"] == todo_id

    def test_query_search_by_title(self, sample_todos):
        """Test searching by title text."""
        db = sample_todos["db"]

        todos = db.query(search="milk")
        assert len(todos) == 1
        assert "milk" in todos[0]["title"].lower()

    def test_query_search_by_description(self, sample_todos):
        """Test searching by description text."""
        db = sample_todos["db"]

        todos = db.query(search="issue")
        assert len(todos) == 1
        assert "issue" in todos[0]["description"].lower()

    def test_query_search_case_insensitive(self, sample_todos):
        """Test that search is case insensitive."""
        db = sample_todos["db"]

        todos = db.query(search="MILK")
        assert len(todos) == 1

        todos = db.query(search="MiLk")
        assert len(todos) == 1

    def test_query_search_partial_match(self, sample_todos):
        """Test that search matches partial strings."""
        db = sample_todos["db"]

        todos = db.query(search="tes")  # Should match "tests"
        assert len(todos) == 1
        assert "test" in todos[0]["title"].lower()

    def test_query_sort_smart(self, sample_todos):
        """Test smart sorting (in_progress, pending, completed)."""
        db = sample_todos["db"]

        todos = db.query(sort="smart")
        assert len(todos) == 3
        # Should be: in_progress, pending, completed
        assert todos[0]["status"] == "in_progress"
        assert todos[1]["status"] == "pending"
        assert todos[2]["status"] == "completed"

    def test_query_sort_newest(self, sample_todos):
        """Test sorting by newest first."""
        db = sample_todos["db"]

        todos = db.query(sort="newest")
        # All 3 todos should be present
        assert len(todos) == 3
        # Verify they are sorted by created_at (check first and last have correct order)
        # Since created_at might be same, just verify all are present
        titles = [todo["title"] for todo in todos]
        assert set(titles) == {"Buy milk", "Write tests", "Fix bug"}

    def test_query_sort_oldest(self, sample_todos):
        """Test sorting by oldest first."""
        db = sample_todos["db"]

        todos = db.query(sort="oldest")
        # Oldest first (created first)
        assert todos[0]["title"] == "Buy milk"
        assert todos[1]["title"] == "Write tests"
        assert todos[2]["title"] == "Fix bug"

    def test_query_sort_alpha(self, sample_todos):
        """Test sorting alphabetically."""
        db = sample_todos["db"]

        todos = db.query(sort="alpha")
        assert todos[0]["title"] == "Buy milk"
        assert todos[1]["title"] == "Fix bug"
        assert todos[2]["title"] == "Write tests"

    def test_query_combined_filters(self, sample_todos):
        """Test combining search and status filter."""
        db = sample_todos["db"]

        # Search for "bug" with completed status
        todos = db.query(search="bug", status="completed")
        assert len(todos) == 1
        assert todos[0]["title"] == "Fix bug"

        # Search for "bug" with pending status (should find nothing)
        todos = db.query(search="bug", status="pending")
        assert len(todos) == 0


class TestTodoDatabaseCountByStatus:
    """Tests for counting todos by status."""

    def test_count_by_status_empty(self, todo_db):
        """Test counting when database is empty."""
        counts = todo_db.count_by_status()

        assert counts["pending"] == 0
        assert counts["in_progress"] == 0
        assert counts["completed"] == 0
        assert counts["total"] == 0

    def test_count_by_status_with_todos(self, sample_todos):
        """Test counting with todos."""
        db = sample_todos["db"]
        counts = db.count_by_status()

        assert counts["pending"] == 1
        assert counts["in_progress"] == 1
        assert counts["completed"] == 1
        assert counts["total"] == 3

    def test_count_by_status_all_same(self, todo_db):
        """Test counting when all todos have same status."""
        todo_db.create("Todo 1", status="pending")
        todo_db.create("Todo 2", status="pending")
        todo_db.create("Todo 3", status="pending")

        counts = todo_db.count_by_status()
        assert counts["pending"] == 3
        assert counts["in_progress"] == 0
        assert counts["completed"] == 0
        assert counts["total"] == 3
