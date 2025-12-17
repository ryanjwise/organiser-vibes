"""Todo-specific database operations."""

from datetime import datetime
from typing import Optional

from organiser.core.database import Database


class TodoDatabase:
    """Manages database operations for todos.

    This class handles all CRUD operations and queries for the todos table.
    """

    def __init__(self, db_path: str = "data/organiser.db"):
        """Initialize the todo database.

        Args:
            db_path: Path to the SQLite database file
        """
        self.db = Database(db_path)
        self._create_schema()

    def _create_schema(self) -> None:
        """Create the todos table if it doesn't exist."""
        with self.db.transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS todos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    status TEXT DEFAULT 'pending',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    completed_at DATETIME DEFAULT NULL
                )
            """)

    def create(
        self,
        title: str,
        description: Optional[str] = None,
        status: str = "pending"
    ) -> int:
        """Create a new todo.

        Args:
            title: The todo title (required)
            description: The todo description (optional)
            status: The todo status (default: "pending")

        Returns:
            int: The ID of the created todo
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                INSERT INTO todos (title, description, status)
                VALUES (?, ?, ?)
                """,
                (title, description, status)
            )
            return cursor.lastrowid

    def get_all(self) -> list[dict]:
        """Get all todos.

        Returns:
            list[dict]: List of all todos as dictionaries
        """
        cursor = self.db.execute(
            "SELECT * FROM todos ORDER BY created_at DESC"
        )
        return [dict(row) for row in cursor.fetchall()]

    def find(self, todo_id: int) -> Optional[dict]:
        """Find a todo by ID.

        Args:
            todo_id: The todo ID

        Returns:
            dict or None: The todo as a dictionary, or None if not found
        """
        cursor = self.db.execute(
            "SELECT * FROM todos WHERE id = ?",
            (todo_id,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None

    def update(
        self,
        todo_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[str] = None
    ) -> bool:
        """Update a todo.

        Args:
            todo_id: The todo ID
            title: New title (optional)
            description: New description (optional)
            status: New status (optional)

        Returns:
            bool: True if updated, False if not found
        """
        # Build update query dynamically based on provided fields
        updates = []
        params = []

        if title is not None:
            updates.append("title = ?")
            params.append(title)

        if description is not None:
            updates.append("description = ?")
            params.append(description)

        if status is not None:
            updates.append("status = ?")
            params.append(status)

            # Set completed_at if status is completed
            if status == "completed":
                updates.append("completed_at = ?")
                params.append(datetime.now().isoformat())
            elif status in ("pending", "in_progress"):
                updates.append("completed_at = NULL")

        if not updates:
            return False

        # Always update updated_at
        updates.append("updated_at = CURRENT_TIMESTAMP")
        params.append(todo_id)

        query = f"UPDATE todos SET {', '.join(updates)} WHERE id = ?"

        with self.db.transaction() as conn:
            cursor = conn.execute(query, params)
            return cursor.rowcount > 0

    def destroy(self, todo_id: int) -> bool:
        """Delete a todo.

        Args:
            todo_id: The todo ID

        Returns:
            bool: True if deleted, False if not found
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM todos WHERE id = ?",
                (todo_id,)
            )
            return cursor.rowcount > 0

    def query(
        self,
        search: Optional[str] = None,
        status: Optional[str] = None,
        sort: str = "smart"
    ) -> list[dict]:
        """Query todos with search, filter, and sort.

        Args:
            search: Search term (searches ID, title, description)
            status: Filter by status ("pending", "in_progress", "completed", "all")
            sort: Sort order ("smart", "newest", "oldest", "updated", "alpha")

        Returns:
            list[dict]: List of matching todos
        """
        query_parts = ["SELECT * FROM todos"]
        where_clauses = []
        params = []

        # Filter by status
        if status and status != "all":
            where_clauses.append("status = ?")
            params.append(status)

        # Search
        if search:
            # Try to parse as ID first
            try:
                todo_id = int(search)
                where_clauses.append("id = ?")
                params.append(todo_id)
            except ValueError:
                # Search in title and description
                where_clauses.append("(title LIKE ? OR description LIKE ?)")
                search_pattern = f"%{search}%"
                params.extend([search_pattern, search_pattern])

        # Add WHERE clause if needed
        if where_clauses:
            query_parts.append("WHERE " + " AND ".join(where_clauses))

        # Sorting
        if sort == "smart":
            # Smart sort prioritizes active work for optimal workflow:
            # 1. In-progress items first (most urgent - currently being worked on)
            # 2. Pending items next (waiting to start - need attention)
            # 3. Completed items last (done - lower priority to review)
            # Within each status group, sort by most recently updated
            query_parts.append(
                "ORDER BY "
                "CASE status "
                "WHEN 'in_progress' THEN 1 "
                "WHEN 'pending' THEN 2 "
                "WHEN 'completed' THEN 3 "
                "END, "
                "updated_at DESC"
            )
        elif sort == "newest":
            query_parts.append("ORDER BY created_at DESC")
        elif sort == "oldest":
            query_parts.append("ORDER BY created_at ASC")
        elif sort == "updated":
            query_parts.append("ORDER BY updated_at DESC")
        elif sort == "alpha":
            query_parts.append("ORDER BY title ASC")

        query = " ".join(query_parts)
        cursor = self.db.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]

    def count_by_status(self) -> dict[str, int]:
        """Get count of todos by status.

        Returns:
            dict: Dictionary with counts by status
        """
        cursor = self.db.execute("""
            SELECT status, COUNT(*) as count
            FROM todos
            GROUP BY status
        """)
        counts = {row["status"]: row["count"] for row in cursor.fetchall()}

        # Ensure all statuses are present
        for status in ["pending", "in_progress", "completed"]:
            counts.setdefault(status, 0)

        counts["total"] = sum(counts.values())
        return counts
