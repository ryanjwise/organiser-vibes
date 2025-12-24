"""Data models for RSS feeds and feed items."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Feed:
    """Represents an RSS feed.

    Attributes:
        id: Unique identifier
        url: Feed URL
        title: Feed title (fetched from RSS metadata)
        description: Feed description
        last_fetched_at: Last time feed was fetched
        created_at: Creation timestamp
        updated_at: Last update timestamp
    """
    id: int
    url: str
    title: Optional[str]
    description: Optional[str]
    last_fetched_at: Optional[str]
    created_at: str
    updated_at: str

    @classmethod
    def from_dict(cls, data: dict) -> "Feed":
        """Create a Feed from a dictionary.

        Args:
            data: Dictionary containing feed data

        Returns:
            Feed: A new Feed instance
        """
        return cls(
            id=data["id"],
            url=data["url"],
            title=data.get("title"),
            description=data.get("description"),
            last_fetched_at=data.get("last_fetched_at"),
            created_at=data["created_at"],
            updated_at=data["updated_at"]
        )

    def to_dict(self) -> dict:
        """Convert Feed to a dictionary.

        Returns:
            dict: Feed data as a dictionary
        """
        return {
            "id": self.id,
            "url": self.url,
            "title": self.title,
            "description": self.description,
            "last_fetched_at": self.last_fetched_at,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

    @property
    def display_title(self) -> str:
        """Get display title (title or URL if no title).

        Returns:
            str: Display title
        """
        return self.title or self.url


@dataclass
class FeedItem:
    """Represents an item from an RSS feed.

    Attributes:
        id: Unique identifier
        feed_id: ID of the parent feed
        title: Item title
        link: Item URL
        description: Item description/summary (for future reader)
        content: Full item content (for future reader)
        published_at: Publication timestamp
        guid: Unique identifier from RSS feed
        created_at: Creation timestamp
        viewed_at: When the item was read (None if unread)
        saved_at: When the item was saved (None if not saved)
        note: User note for saved items
        feed_title: Title of the parent feed (for saved items display)
    """
    id: int
    feed_id: int
    title: str
    link: str
    description: Optional[str]
    content: Optional[str]
    published_at: Optional[str]
    guid: str
    created_at: str
    viewed_at: Optional[str] = None
    saved_at: Optional[str] = None
    note: Optional[str] = None
    feed_title: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> "FeedItem":
        """Create a FeedItem from a dictionary.

        Args:
            data: Dictionary containing feed item data

        Returns:
            FeedItem: A new FeedItem instance
        """
        return cls(
            id=data["id"],
            feed_id=data["feed_id"],
            title=data["title"],
            link=data["link"],
            description=data.get("description"),
            content=data.get("content"),
            published_at=data.get("published_at"),
            guid=data["guid"],
            created_at=data["created_at"],
            viewed_at=data.get("viewed_at"),
            saved_at=data.get("saved_at"),
            note=data.get("note"),
            feed_title=data.get("feed_title")
        )

    def to_dict(self) -> dict:
        """Convert FeedItem to a dictionary.

        Returns:
            dict: FeedItem data as a dictionary
        """
        return {
            "id": self.id,
            "feed_id": self.feed_id,
            "title": self.title,
            "link": self.link,
            "description": self.description,
            "content": self.content,
            "published_at": self.published_at,
            "guid": self.guid,
            "created_at": self.created_at,
            "viewed_at": self.viewed_at,
            "saved_at": self.saved_at,
            "note": self.note,
            "feed_title": self.feed_title
        }

    @property
    def is_viewed(self) -> bool:
        """Check if item has been viewed.

        Returns:
            bool: True if item has been viewed
        """
        return self.viewed_at is not None

    @property
    def is_saved(self) -> bool:
        """Check if item is saved.

        Returns:
            bool: True if item is saved
        """
        return self.saved_at is not None

    @property
    def display_date(self) -> str:
        """Get formatted publication date.

        Returns:
            str: Formatted date or 'Unknown'
        """
        if not self.published_at:
            return "Unknown"

        try:
            # Parse ISO format datetime
            dt = datetime.fromisoformat(self.published_at.replace('Z', '+00:00'))
            return dt.strftime("%Y-%m-%d %H:%M")
        except (ValueError, AttributeError):
            return self.published_at


def validate_url(url: str) -> tuple[bool, Optional[str]]:
    """Validate a feed URL.

    Args:
        url: The URL to validate

    Returns:
        tuple: (is_valid, error_message)
    """
    if not url:
        return False, "URL is required"

    if not isinstance(url, str):
        return False, "URL must be a string"

    url = url.strip()
    if not url:
        return False, "URL cannot be empty"

    if len(url) > 2048:
        return False, "URL is too long (max 2048 characters)"

    # Basic URL format check
    if not (url.startswith("http://") or url.startswith("https://")):
        return False, "URL must start with http:// or https://"

    return True, None


def validate_feed_title(title: str) -> tuple[bool, Optional[str]]:
    """Validate a feed title.

    Args:
        title: The title to validate

    Returns:
        tuple: (is_valid, error_message)
    """
    if not title:
        return True, None  # Title is optional

    if not isinstance(title, str):
        return False, "Title must be a string"

    title = title.strip()
    if len(title) > 255:
        return False, "Title is too long (max 255 characters)"

    return True, None


def format_date(date_str: Optional[str]) -> str:
    """Format a date string for display.

    Args:
        date_str: ISO format date string

    Returns:
        str: Formatted date or 'Unknown'
    """
    if not date_str:
        return "Unknown"

    try:
        dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        return dt.strftime("%Y-%m-%d %H:%M")
    except (ValueError, AttributeError):
        return date_str
