"""Tests for RSS feed parsing."""

from unittest.mock import MagicMock, patch

import pytest

from organiser.apps.rss.parser import FeedParser


class TestFeedParser:
    """Tests for FeedParser class."""

    def test_fetch_feed_success(self):
        """Test successful feed parsing."""
        # Mock feedparser response
        mock_feed = MagicMock()
        mock_feed.bozo = False
        mock_feed.feed.get = lambda key, default="": {
            "title": "Test Feed",
            "description": "A test feed"
        }.get(key, default)
        mock_feed.entries = [
            {
                "title": "Article 1",
                "link": "https://example.com/article1",
                "id": "guid-1",
                "summary": "Summary 1",
            }
        ]

        with patch("feedparser.parse", return_value=mock_feed):
            success, data, error = FeedParser.fetch_feed("https://example.com/feed.xml")

        assert success is True
        assert error is None
        assert data["title"] == "Test Feed"
        assert len(data["items"]) == 1
        assert data["items"][0]["title"] == "Article 1"

    def test_fetch_feed_no_entries(self):
        """Test feed with no entries."""
        mock_feed = MagicMock()
        mock_feed.bozo = False
        mock_feed.feed.get = lambda key, default="": {}
        mock_feed.entries = []

        with patch("feedparser.parse", return_value=mock_feed):
            success, data, error = FeedParser.fetch_feed("https://example.com/feed.xml")

        assert success is False
        assert "No feed content" in error

    def test_fetch_feed_bozo_with_entries(self):
        """Test feed with bozo error but still has entries (recoverable)."""
        mock_feed = MagicMock()
        mock_feed.bozo = True
        mock_feed.bozo_exception = Exception("Minor XML warning")
        mock_feed.feed.get = lambda key, default="": {"title": "Test"}.get(key, default)
        mock_feed.entries = [
            {
                "title": "Article",
                "link": "https://example.com/article",
                "id": "guid-1",
            }
        ]

        with patch("feedparser.parse", return_value=mock_feed):
            success, data, error = FeedParser.fetch_feed("https://example.com/feed.xml")

        # Should succeed because we have entries
        assert success is True
        assert len(data["items"]) == 1

    def test_fetch_feed_bozo_no_entries(self):
        """Test feed with bozo error and no entries (failure)."""
        mock_feed = MagicMock()
        mock_feed.bozo = True
        mock_feed.bozo_exception = Exception("Serious error")
        mock_feed.entries = []

        with patch("feedparser.parse", return_value=mock_feed):
            success, data, error = FeedParser.fetch_feed("https://example.com/feed.xml")

        assert success is False
        assert "parsing error" in error.lower()

    def test_fetch_feed_network_error(self):
        """Test handling of network errors."""
        with patch("feedparser.parse", side_effect=Exception("Connection failed")):
            success, data, error = FeedParser.fetch_feed("https://example.com/feed.xml")

        assert success is False
        assert "Connection failed" in error


class TestExtractItem:
    """Tests for item extraction."""

    def test_extract_item_full(self):
        """Test extracting item with all fields."""
        from time import struct_time
        from types import SimpleNamespace

        entry = SimpleNamespace(
            title="Test Article",
            link="https://example.com/article",
            id="guid-123",
            summary="Article summary",
            content=[{"value": "Full content here"}],
            published_parsed=struct_time((2024, 1, 15, 12, 30, 0, 0, 15, 0))
        )
        # Add .get() method to match feedparser behavior
        entry.get = lambda key, default="": getattr(entry, key, default)

        result = FeedParser._extract_item(entry)

        assert result is not None
        assert result["title"] == "Test Article"
        assert result["link"] == "https://example.com/article"
        assert result["guid"] == "guid-123"
        assert result["description"] == "Article summary"
        assert result["content"] == "Full content here"
        assert result["published_at"] is not None

    def test_extract_item_minimal(self):
        """Test extracting item with minimal fields."""
        entry = {
            "title": "Test Article",
            "link": "https://example.com/article",
        }

        result = FeedParser._extract_item(entry)

        assert result is not None
        assert result["title"] == "Test Article"
        assert result["link"] == "https://example.com/article"
        assert result["guid"] == "https://example.com/article"  # Falls back to link

    def test_extract_item_missing_title(self):
        """Test extracting item without title returns None."""
        entry = {
            "link": "https://example.com/article",
        }

        result = FeedParser._extract_item(entry)

        assert result is None

    def test_extract_item_missing_link(self):
        """Test extracting item without link returns None."""
        entry = {
            "title": "Test Article",
        }

        result = FeedParser._extract_item(entry)

        assert result is None

    def test_extract_item_empty_title(self):
        """Test extracting item with empty title returns None."""
        entry = {
            "title": "   ",
            "link": "https://example.com/article",
        }

        result = FeedParser._extract_item(entry)

        assert result is None

    def test_extract_item_uses_guid_over_link(self):
        """Test that guid field is preferred over link."""
        entry = {
            "title": "Test",
            "link": "https://example.com/article",
            "guid": "unique-guid-123",
        }

        result = FeedParser._extract_item(entry)

        assert result["guid"] == "unique-guid-123"

    def test_extract_item_uses_id_field(self):
        """Test that id field is used as guid."""
        entry = {
            "title": "Test",
            "link": "https://example.com/article",
            "id": "id-field-value",
        }

        result = FeedParser._extract_item(entry)

        assert result["guid"] == "id-field-value"

    def test_extract_item_description_fallback(self):
        """Test description falls back from summary to description."""
        entry = {
            "title": "Test",
            "link": "https://example.com/article",
            "description": "Description field content",
        }

        result = FeedParser._extract_item(entry)

        assert result["description"] == "Description field content"

    def test_extract_item_updated_date(self):
        """Test using updated_parsed when published_parsed not available."""
        from time import struct_time
        from types import SimpleNamespace

        entry = SimpleNamespace(
            title="Test",
            link="https://example.com/article",
            updated_parsed=struct_time((2024, 1, 15, 12, 30, 0, 0, 15, 0))
        )
        # Add .get() method to match feedparser behavior
        entry.get = lambda key, default="": getattr(entry, key, default)

        result = FeedParser._extract_item(entry)

        assert result["published_at"] is not None
