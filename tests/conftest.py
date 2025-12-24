"""Shared test fixtures for all tests."""

import tempfile
from pathlib import Path

import pytest

from organiser.apps.rss.database import RSSDatabase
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


@pytest.fixture
def rss_db(temp_db):
    """RSSDatabase instance with temporary database.

    Provides a clean RSSDatabase instance for each test with an empty database.
    """
    db = RSSDatabase(temp_db)
    yield db
    # Clean up
    db.db.close()
    # Reset singleton for next test
    Database._instance = None


@pytest.fixture
def sample_feeds(rss_db):
    """Create sample feeds for testing.

    Creates two feeds with sample items.
    """
    id1 = rss_db.create("https://example.com/feed1.xml", "Tech News")
    id2 = rss_db.create("https://example.com/feed2.xml", "Python Blog")

    # Add some items to the first feed
    rss_db.create_item(
        feed_id=id1,
        title="Article 1",
        link="https://example.com/article1",
        guid="guid-1",
        description="Description 1",
        published_at="2024-01-01T12:00:00"
    )
    rss_db.create_item(
        feed_id=id1,
        title="Article 2",
        link="https://example.com/article2",
        guid="guid-2",
        description="Description 2",
        published_at="2024-01-02T12:00:00"
    )

    return {
        "ids": [id1, id2],
        "db": rss_db
    }
