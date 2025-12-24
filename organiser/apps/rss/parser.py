"""RSS feed parsing utilities."""

from typing import Any, Optional

import feedparser


class FeedParser:
    """Utility class for fetching and parsing RSS feeds."""

    # Maximum number of items to return from a feed
    MAX_ITEMS = 50

    @staticmethod
    def fetch_feed(url: str) -> tuple[bool, Optional[dict], Optional[str]]:
        """Fetch and parse an RSS feed.

        Args:
            url: The feed URL

        Returns:
            tuple: (success, feed_data, error_message)
                - success: Whether the fetch was successful
                - feed_data: Dictionary with 'title', 'description', 'items' if successful
                - error_message: Error message if unsuccessful
        """
        try:
            # Parse the feed (feedparser handles HTTP fetching)
            feed = feedparser.parse(url)

            # Check for parsing errors
            if feed.bozo and feed.bozo_exception:
                # Some bozo exceptions are recoverable (e.g., XML warnings)
                # Only fail on serious errors
                error_type = type(feed.bozo_exception).__name__
                if not feed.entries:
                    return False, None, f"Feed parsing error: {error_type}"

            # Check if we got any entries
            if not feed.entries and not feed.feed.get("title"):
                return False, None, "No feed content found at URL"

            # Extract feed metadata
            feed_data = {
                "title": feed.feed.get("title", ""),
                "description": feed.feed.get("description", ""),
                "items": []
            }

            # Extract items (limit to MAX_ITEMS)
            for entry in feed.entries[:FeedParser.MAX_ITEMS]:
                item = FeedParser._extract_item(entry)
                if item:
                    feed_data["items"].append(item)

            return True, feed_data, None

        except Exception as e:
            return False, None, f"Failed to fetch feed: {str(e)}"

    @staticmethod
    def _extract_item(entry: Any) -> Optional[dict]:
        """Extract item data from a feed entry.

        Args:
            entry: feedparser entry object

        Returns:
            dict: Item data or None if extraction failed
        """
        # Title is required
        title = entry.get("title", "").strip()
        if not title:
            return None

        # Link is required
        link = entry.get("link", "").strip()
        if not link:
            return None

        # Generate a unique ID (guid or link)
        guid = entry.get("id") or entry.get("guid") or link

        # Get description (summary)
        description = entry.get("summary", "")
        if not description:
            description = entry.get("description", "")

        # Get full content if available
        content = ""
        if entry.get("content"):
            # Content is usually a list of content objects
            content_list = entry.get("content", [])
            if content_list and isinstance(content_list, list):
                content = content_list[0].get("value", "")
        if not content:
            content = description

        # Get publication date
        published_at = None
        if entry.get("published_parsed"):
            from time import mktime
            from datetime import datetime
            try:
                timestamp = mktime(entry.published_parsed)
                dt = datetime.fromtimestamp(timestamp)
                published_at = dt.isoformat()
            except (ValueError, OverflowError, TypeError):
                pass

        if not published_at and entry.get("updated_parsed"):
            from time import mktime
            from datetime import datetime
            try:
                timestamp = mktime(entry.updated_parsed)
                dt = datetime.fromtimestamp(timestamp)
                published_at = dt.isoformat()
            except (ValueError, OverflowError, TypeError):
                pass

        return {
            "title": title,
            "link": link,
            "description": description,
            "content": content,
            "published_at": published_at,
            "guid": guid
        }
