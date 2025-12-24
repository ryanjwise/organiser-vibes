"""Tests for RSS database operations."""

import pytest

from organiser.apps.rss.database import RSSDatabase


class TestRSSDatabaseCreate:
    """Tests for creating feeds."""

    def test_create_feed(self, rss_db):
        """Test creating a new feed."""
        feed_id = rss_db.create("https://example.com/feed.xml", "Test Feed")

        assert feed_id is not None
        assert feed_id > 0

    def test_create_feed_minimal(self, rss_db):
        """Test creating feed with only URL."""
        feed_id = rss_db.create("https://example.com/feed.xml")

        assert feed_id is not None
        feed = rss_db.find(feed_id)
        assert feed["url"] == "https://example.com/feed.xml"
        assert feed["title"] is None

    def test_create_feed_duplicate_url(self, rss_db):
        """Test creating feed with duplicate URL fails."""
        rss_db.create("https://example.com/feed.xml")

        with pytest.raises(Exception):
            rss_db.create("https://example.com/feed.xml")


class TestRSSDatabaseRead:
    """Tests for reading feeds."""

    def test_get_all_empty(self, rss_db):
        """Test getting all feeds when empty."""
        feeds = rss_db.get_all()
        assert feeds == []

    def test_get_all_with_feeds(self, sample_feeds):
        """Test getting all feeds."""
        db = sample_feeds["db"]
        feeds = db.get_all()

        assert len(feeds) == 2

    def test_find_existing(self, sample_feeds):
        """Test finding an existing feed."""
        db = sample_feeds["db"]
        feed_id = sample_feeds["ids"][0]

        feed = db.find(feed_id)

        assert feed is not None
        assert feed["id"] == feed_id
        assert feed["title"] == "Tech News"

    def test_find_nonexistent(self, rss_db):
        """Test finding a non-existent feed."""
        feed = rss_db.find(999)
        assert feed is None


class TestRSSDatabaseUpdate:
    """Tests for updating feeds."""

    def test_update_title(self, sample_feeds):
        """Test updating feed title."""
        db = sample_feeds["db"]
        feed_id = sample_feeds["ids"][0]

        db.update(feed_id, title="Updated Title")

        feed = db.find(feed_id)
        assert feed["title"] == "Updated Title"

    def test_update_url(self, sample_feeds):
        """Test updating feed URL."""
        db = sample_feeds["db"]
        feed_id = sample_feeds["ids"][0]

        db.update(feed_id, url="https://new-url.com/feed.xml")

        feed = db.find(feed_id)
        assert feed["url"] == "https://new-url.com/feed.xml"

    def test_update_last_fetched(self, sample_feeds):
        """Test updating last fetched timestamp."""
        db = sample_feeds["db"]
        feed_id = sample_feeds["ids"][0]

        db.update(feed_id, last_fetched_at="2024-01-15T12:00:00")

        feed = db.find(feed_id)
        assert feed["last_fetched_at"] == "2024-01-15T12:00:00"


class TestRSSDatabaseDelete:
    """Tests for deleting feeds."""

    def test_destroy_feed(self, sample_feeds):
        """Test deleting a feed."""
        db = sample_feeds["db"]
        feed_id = sample_feeds["ids"][0]

        db.destroy(feed_id)

        feed = db.find(feed_id)
        assert feed is None

    def test_destroy_cascades_items(self, sample_feeds):
        """Test that deleting a feed also deletes its items."""
        db = sample_feeds["db"]
        feed_id = sample_feeds["ids"][0]

        # Verify items exist
        items_before = db.get_items_by_feed(feed_id)
        assert len(items_before) > 0

        # Delete feed
        db.destroy(feed_id)

        # Verify items are gone
        items_after = db.get_items_by_feed(feed_id)
        assert len(items_after) == 0


class TestRSSDatabaseItems:
    """Tests for feed item operations."""

    def test_create_item(self, rss_db):
        """Test creating a feed item."""
        feed_id = rss_db.create("https://example.com/feed.xml")
        item_id = rss_db.create_item(
            feed_id=feed_id,
            title="Test Article",
            link="https://example.com/article",
            guid="guid-123"
        )

        assert item_id is not None
        assert item_id > 0

    def test_create_item_duplicate_guid(self, rss_db):
        """Test creating item with duplicate guid returns None."""
        feed_id = rss_db.create("https://example.com/feed.xml")

        # First item
        item_id1 = rss_db.create_item(
            feed_id=feed_id,
            title="Article 1",
            link="https://example.com/article1",
            guid="same-guid"
        )

        # Duplicate guid
        item_id2 = rss_db.create_item(
            feed_id=feed_id,
            title="Article 2",
            link="https://example.com/article2",
            guid="same-guid"
        )

        assert item_id1 is not None
        assert item_id2 is None  # Duplicate returns None

    def test_get_items_by_feed(self, sample_feeds):
        """Test getting items for a feed."""
        db = sample_feeds["db"]
        feed_id = sample_feeds["ids"][0]

        items = db.get_items_by_feed(feed_id)

        assert len(items) == 2
        assert items[0]["title"] in ["Article 1", "Article 2"]

    def test_get_items_by_feed_empty(self, sample_feeds):
        """Test getting items for feed with no items."""
        db = sample_feeds["db"]
        feed_id = sample_feeds["ids"][1]  # Second feed has no items

        items = db.get_items_by_feed(feed_id)

        assert len(items) == 0

    def test_clear_items(self, sample_feeds):
        """Test clearing all items for a feed."""
        db = sample_feeds["db"]
        feed_id = sample_feeds["ids"][0]

        db.clear_items(feed_id)

        items = db.get_items_by_feed(feed_id)
        assert len(items) == 0

    def test_find_item(self, sample_feeds):
        """Test finding a specific item."""
        db = sample_feeds["db"]
        feed_id = sample_feeds["ids"][0]

        items = db.get_items_by_feed(feed_id)
        item_id = items[0]["id"]

        item = db.find_item(item_id)

        assert item is not None
        assert item["id"] == item_id

    def test_get_item_count(self, sample_feeds):
        """Test getting item count for a feed."""
        db = sample_feeds["db"]
        feed_id = sample_feeds["ids"][0]

        count = db.get_item_count(feed_id)

        assert count == 2


class TestRSSDatabaseQuery:
    """Tests for querying items."""

    def test_query_items_all(self, sample_feeds):
        """Test querying all items."""
        db = sample_feeds["db"]

        items = db.query_items()

        assert len(items) == 2  # All items from all feeds

    def test_query_items_by_feed(self, sample_feeds):
        """Test querying items by feed."""
        db = sample_feeds["db"]
        feed_id = sample_feeds["ids"][0]

        items = db.query_items(feed_id=feed_id)

        assert len(items) == 2
        for item in items:
            assert item["feed_id"] == feed_id

    def test_query_items_search(self, sample_feeds):
        """Test searching items."""
        db = sample_feeds["db"]

        items = db.query_items(search="Article 1")

        assert len(items) == 1
        assert items[0]["title"] == "Article 1"

    def test_query_items_sort_oldest(self, sample_feeds):
        """Test sorting items by oldest first."""
        db = sample_feeds["db"]

        items = db.query_items(sort="oldest")

        # First item should be older
        if len(items) >= 2:
            assert items[0]["published_at"] <= items[1]["published_at"]

    def test_query_items_sort_title(self, sample_feeds):
        """Test sorting items by title."""
        db = sample_feeds["db"]

        items = db.query_items(sort="title")

        if len(items) >= 2:
            assert items[0]["title"] <= items[1]["title"]
