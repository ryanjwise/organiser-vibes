"""Shared test fixtures for all tests."""

import tempfile
from pathlib import Path

import pytest

from organiser.apps.todos.database import TodoDatabase
from organiser.core.database import Database


@pytest.fixture
def temp_db():
    """Temporary database for testing.

    Creates a temporary database file that is automatically cleaned up
    after the test completes.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        yield str(db_path)


@pytest.fixture
def todo_db(temp_db):
    """TodoDatabase instance with temporary database.

    Provides a clean TodoDatabase instance for each test with an empty database.
    """
    db = TodoDatabase(temp_db)
    yield db
    # Clean up
    db.db.close()
    # Reset singleton for next test
    Database._instance = None


@pytest.fixture
def sample_todos(todo_db):
    """Create sample todos for testing.

    Creates three todos with different statuses:
    - Todo 1: pending
    - Todo 2: in_progress
    - Todo 3: completed
    """
    id1 = todo_db.create("Buy milk", "Get whole milk from store", "pending")
    id2 = todo_db.create("Write tests", "Add comprehensive test coverage", "in_progress")
    id3 = todo_db.create("Fix bug", "Resolve issue #123", "completed")

    # Update the completed todo to have completed_at set
    todo_db.update(id3, status="completed")

    return {
        "ids": [id1, id2, id3],
        "db": todo_db
    }
