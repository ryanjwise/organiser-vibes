"""Tests for RSS models and validators."""

import pytest

from organiser.apps.rss.models import (
    Feed,
    FeedItem,
    format_date,
    validate_feed_title,
    validate_url,
)


class TestFeed:
    """Tests for Feed model."""

    def test_from_dict(self):
        """Test creating Feed from dictionary."""
        data = {
            "id": 1,
            "url": "https://example.com/feed.xml",
            "title": "Test Feed",
            "description": "A test feed",
            "last_fetched_at": "2024-01-01T12:00:00",
            "created_at": "2024-01-01T10:00:00",
            "updated_at": "2024-01-01T11:00:00"
        }
        feed = Feed.from_dict(data)

        assert feed.id == 1
        assert feed.url == "https://example.com/feed.xml"
        assert feed.title == "Test Feed"
        assert feed.description == "A test feed"

    def test_to_dict(self):
        """Test converting Feed to dictionary."""
        feed = Feed(
            id=1,
            url="https://example.com/feed.xml",
            title="Test Feed",
            description="A test feed",
            last_fetched_at="2024-01-01T12:00:00",
            created_at="2024-01-01T10:00:00",
            updated_at="2024-01-01T11:00:00"
        )
        data = feed.to_dict()

        assert data["id"] == 1
        assert data["url"] == "https://example.com/feed.xml"
        assert data["title"] == "Test Feed"

    def test_display_title_with_title(self):
        """Test display_title returns title when available."""
        feed = Feed(
            id=1,
            url="https://example.com/feed.xml",
            title="Test Feed",
            description=None,
            last_fetched_at=None,
            created_at="2024-01-01T10:00:00",
            updated_at="2024-01-01T11:00:00"
        )
        assert feed.display_title == "Test Feed"

    def test_display_title_without_title(self):
        """Test display_title returns URL when no title."""
        feed = Feed(
            id=1,
            url="https://example.com/feed.xml",
            title=None,
            description=None,
            last_fetched_at=None,
            created_at="2024-01-01T10:00:00",
            updated_at="2024-01-01T11:00:00"
        )
        assert feed.display_title == "https://example.com/feed.xml"


class TestFeedItem:
    """Tests for FeedItem model."""

    def test_from_dict(self):
        """Test creating FeedItem from dictionary."""
        data = {
            "id": 1,
            "feed_id": 1,
            "title": "Test Article",
            "link": "https://example.com/article",
            "description": "Article description",
            "content": "Full content",
            "published_at": "2024-01-01T12:00:00",
            "guid": "guid-123",
            "created_at": "2024-01-01T10:00:00"
        }
        item = FeedItem.from_dict(data)

        assert item.id == 1
        assert item.feed_id == 1
        assert item.title == "Test Article"
        assert item.link == "https://example.com/article"
        assert item.guid == "guid-123"

    def test_to_dict(self):
        """Test converting FeedItem to dictionary."""
        item = FeedItem(
            id=1,
            feed_id=1,
            title="Test Article",
            link="https://example.com/article",
            description="Article description",
            content="Full content",
            published_at="2024-01-01T12:00:00",
            guid="guid-123",
            created_at="2024-01-01T10:00:00"
        )
        data = item.to_dict()

        assert data["id"] == 1
        assert data["title"] == "Test Article"
        assert data["guid"] == "guid-123"

    def test_display_date_valid(self):
        """Test display_date with valid date."""
        item = FeedItem(
            id=1,
            feed_id=1,
            title="Test",
            link="https://example.com",
            description=None,
            content=None,
            published_at="2024-01-15T14:30:00",
            guid="guid",
            created_at="2024-01-01T10:00:00"
        )
        assert "2024-01-15" in item.display_date

    def test_display_date_none(self):
        """Test display_date with no date."""
        item = FeedItem(
            id=1,
            feed_id=1,
            title="Test",
            link="https://example.com",
            description=None,
            content=None,
            published_at=None,
            guid="guid",
            created_at="2024-01-01T10:00:00"
        )
        assert item.display_date == "Unknown"


class TestValidateUrl:
    """Tests for URL validation."""

    def test_valid_https_url(self):
        """Test valid HTTPS URL."""
        is_valid, error = validate_url("https://example.com/feed.xml")
        assert is_valid is True
        assert error is None

    def test_valid_http_url(self):
        """Test valid HTTP URL."""
        is_valid, error = validate_url("http://example.com/feed.xml")
        assert is_valid is True
        assert error is None

    def test_empty_url(self):
        """Test empty URL."""
        is_valid, error = validate_url("")
        assert is_valid is False
        assert "required" in error.lower()

    def test_whitespace_url(self):
        """Test whitespace-only URL."""
        is_valid, error = validate_url("   ")
        assert is_valid is False
        assert "empty" in error.lower()

    def test_invalid_protocol(self):
        """Test URL with invalid protocol."""
        is_valid, error = validate_url("ftp://example.com/feed.xml")
        assert is_valid is False
        assert "http" in error.lower()

    def test_url_too_long(self):
        """Test URL that is too long."""
        long_url = "https://example.com/" + "a" * 2048
        is_valid, error = validate_url(long_url)
        assert is_valid is False
        assert "long" in error.lower()


class TestValidateFeedTitle:
    """Tests for feed title validation."""

    def test_valid_title(self):
        """Test valid title."""
        is_valid, error = validate_feed_title("Tech News")
        assert is_valid is True
        assert error is None

    def test_empty_title(self):
        """Test empty title (allowed)."""
        is_valid, error = validate_feed_title("")
        assert is_valid is True

    def test_none_title(self):
        """Test None title (allowed)."""
        is_valid, error = validate_feed_title(None)
        assert is_valid is True

    def test_title_too_long(self):
        """Test title that is too long."""
        long_title = "a" * 300
        is_valid, error = validate_feed_title(long_title)
        assert is_valid is False
        assert "long" in error.lower()


class TestFormatDate:
    """Tests for date formatting."""

    def test_format_valid_date(self):
        """Test formatting valid ISO date."""
        result = format_date("2024-01-15T14:30:00")
        assert "2024-01-15" in result

    def test_format_none_date(self):
        """Test formatting None date."""
        result = format_date(None)
        assert result == "Unknown"

    def test_format_invalid_date(self):
        """Test formatting invalid date string."""
        result = format_date("not-a-date")
        assert result == "not-a-date"  # Returns original string
