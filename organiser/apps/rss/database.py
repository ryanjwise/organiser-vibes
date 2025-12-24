"""RSS-specific database operations."""

from datetime import datetime
from typing import Optional

from organiser.core.database import Database


class RSSDatabase:
    """Manages database operations for RSS feeds and items.

    This class handles all CRUD operations and queries for the feeds and feed_items tables.
    """

    def __init__(self, db_path: str = "data/organiser.db"):
        """Initialize the RSS database.

        Args:
            db_path: Path to the SQLite database file
        """
        self.db = Database(db_path)
        self._create_schema()

    def _create_schema(self) -> None:
        """Create the feeds and feed_items tables if they don't exist."""
        with self.db.transaction() as conn:
            # Create feeds table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS feeds (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT UNIQUE NOT NULL,
                    title TEXT,
                    description TEXT,
                    last_fetched_at DATETIME,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create feed_items table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS feed_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    feed_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    link TEXT NOT NULL,
                    description TEXT,
                    content TEXT,
                    published_at DATETIME,
                    guid TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (feed_id) REFERENCES feeds(id) ON DELETE CASCADE,
                    UNIQUE(feed_id, guid)
                )
            """)

    # ==================== Feed CRUD Operations ====================

    def create(
        self,
        url: str,
        title: Optional[str] = None,
        description: Optional[str] = None
    ) -> int:
        """Create a new feed.

        Args:
            url: The feed URL (required, must be unique)
            title: The feed title (optional)
            description: The feed description (optional)

        Returns:
            int: The ID of the created feed
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                INSERT INTO feeds (url, title, description)
                VALUES (?, ?, ?)
                """,
                (url, title, description)
            )
            return cursor.lastrowid

    def get_all(self) -> list[dict]:
        """Get all feeds.

        Returns:
            list[dict]: List of all feeds as dictionaries
        """
        cursor = self.db.execute(
            "SELECT * FROM feeds ORDER BY created_at DESC"
        )
        return [dict(row) for row in cursor.fetchall()]

    def find(self, feed_id: int) -> Optional[dict]:
        """Find a feed by ID.

        Args:
            feed_id: The feed ID

        Returns:
            Optional[dict]: The feed as a dictionary, or None if not found
        """
        cursor = self.db.execute(
            "SELECT * FROM feeds WHERE id = ?",
            (feed_id,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None

    def update(
        self,
        feed_id: int,
        url: Optional[str] = None,
        title: Optional[str] = None,
        description: Optional[str] = None,
        last_fetched_at: Optional[str] = None
    ) -> None:
        """Update a feed.

        Args:
            feed_id: The feed ID
            url: New URL (optional)
            title: New title (optional)
            description: New description (optional)
            last_fetched_at: Last fetch timestamp (optional)
        """
        # Build update query dynamically based on provided fields
        updates = []
        params = []

        if url is not None:
            updates.append("url = ?")
            params.append(url)
        if title is not None:
            updates.append("title = ?")
            params.append(title)
        if description is not None:
            updates.append("description = ?")
            params.append(description)
        if last_fetched_at is not None:
            updates.append("last_fetched_at = ?")
            params.append(last_fetched_at)

        if not updates:
            return

        updates.append("updated_at = CURRENT_TIMESTAMP")
        params.append(feed_id)

        query = f"UPDATE feeds SET {', '.join(updates)} WHERE id = ?"

        with self.db.transaction() as conn:
            conn.execute(query, params)

    def destroy(self, feed_id: int) -> None:
        """Delete a feed and all its items.

        Args:
            feed_id: The feed ID
        """
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM feeds WHERE id = ?", (feed_id,))

    # ==================== Feed Item Operations ====================

    def create_item(
        self,
        feed_id: int,
        title: str,
        link: str,
        guid: str,
        description: Optional[str] = None,
        content: Optional[str] = None,
        published_at: Optional[str] = None
    ) -> Optional[int]:
        """Create a new feed item.

        Args:
            feed_id: The parent feed ID
            title: Item title
            link: Item URL
            guid: Unique identifier from RSS feed
            description: Item description (optional)
            content: Full item content (optional)
            published_at: Publication timestamp (optional)

        Returns:
            int: The ID of the created item, or None if duplicate (already exists)
        """
        try:
            with self.db.transaction() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO feed_items (feed_id, title, link, description, content, published_at, guid)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (feed_id, title, link, description, content, published_at, guid)
                )
                return cursor.lastrowid
        except Exception:
            # Duplicate item (unique constraint on feed_id, guid)
            return None

    def get_items_by_feed(self, feed_id: int, limit: int = 50) -> list[dict]:
        """Get all items for a feed.

        Args:
            feed_id: The feed ID
            limit: Maximum number of items to return (default: 50)

        Returns:
            list[dict]: List of feed items as dictionaries
        """
        cursor = self.db.execute(
            """
            SELECT * FROM feed_items
            WHERE feed_id = ?
            ORDER BY published_at DESC
            LIMIT ?
            """,
            (feed_id, limit)
        )
        return [dict(row) for row in cursor.fetchall()]

    def clear_items(self, feed_id: int) -> None:
        """Delete all items for a feed.

        Args:
            feed_id: The feed ID
        """
        with self.db.transaction() as conn:
            conn.execute("DELETE FROM feed_items WHERE feed_id = ?", (feed_id,))

    def find_item(self, item_id: int) -> Optional[dict]:
        """Find a feed item by ID.

        Args:
            item_id: The item ID

        Returns:
            Optional[dict]: The item as a dictionary, or None if not found
        """
        cursor = self.db.execute(
            "SELECT * FROM feed_items WHERE id = ?",
            (item_id,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None

    def query_items(
        self,
        feed_id: Optional[int] = None,
        search: Optional[str] = None,
        sort: str = "newest"
    ) -> list[dict]:
        """Query feed items with filtering and sorting.

        Args:
            feed_id: Filter by feed ID (optional)
            search: Search term for title or description (optional)
            sort: Sort order - "newest", "oldest", "title" (default: "newest")

        Returns:
            list[dict]: List of matching feed items
        """
        query = "SELECT * FROM feed_items WHERE 1=1"
        params = []

        # Apply feed_id filter
        if feed_id is not None:
            query += " AND feed_id = ?"
            params.append(feed_id)

        # Apply search filter
        if search:
            query += " AND (title LIKE ? OR description LIKE ?)"
            search_pattern = f"%{search}%"
            params.extend([search_pattern, search_pattern])

        # Apply sorting
        if sort == "oldest":
            query += " ORDER BY published_at ASC"
        elif sort == "title":
            query += " ORDER BY title ASC"
        else:  # newest (default)
            query += " ORDER BY published_at DESC"

        cursor = self.db.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]

    def get_item_count(self, feed_id: int) -> int:
        """Get the number of items for a feed.

        Args:
            feed_id: The feed ID

        Returns:
            int: Number of items
        """
        cursor = self.db.execute(
            "SELECT COUNT(*) as count FROM feed_items WHERE feed_id = ?",
            (feed_id,)
        )
        row = cursor.fetchone()
        return row["count"] if row else 0
