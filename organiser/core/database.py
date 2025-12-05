"""Shared database manager for all apps."""

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


class Database:
    """Shared database manager for all apps.

    This is a singleton class that manages a single SQLite database connection
    shared across all apps. It provides thread-safe access and transaction management.

    Example:
        db = Database("data/organiser.db")
        with db.transaction() as conn:
            conn.execute("CREATE TABLE ...")
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls, db_path: str = "data/organiser.db"):
        """Create or return the singleton instance."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self, db_path: str = "data/organiser.db"):
        """Initialize the database connection.

        Args:
            db_path: Path to the SQLite database file
        """
        # Only initialize once
        if self._initialized:
            return

        self.db_path = Path(db_path)
        self._connection = None
        self._initialized = True

        # Ensure the data directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize the connection
        self._get_connection()

    def _get_connection(self) -> sqlite3.Connection:
        """Get or create the database connection."""
        if self._connection is None:
            self._connection = sqlite3.connect(
                str(self.db_path),
                check_same_thread=False,  # Allow use from multiple threads
                timeout=10.0,  # Wait up to 10 seconds for locks
            )
            # Enable foreign keys
            self._connection.execute("PRAGMA foreign_keys = ON")
            # Return rows as dictionaries
            self._connection.row_factory = sqlite3.Row

        return self._connection

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Context manager for database transactions.

        Automatically commits on success, rolls back on error.

        Example:
            with db.transaction() as conn:
                conn.execute("INSERT INTO todos ...")

        Yields:
            sqlite3.Connection: The database connection
        """
        conn = self._get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    def execute(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute a query without a transaction.

        Use this for SELECT queries or when you want to manage transactions manually.

        Args:
            query: SQL query to execute
            params: Query parameters

        Returns:
            sqlite3.Cursor: The query cursor
        """
        conn = self._get_connection()
        return conn.execute(query, params)

    def close(self):
        """Close the database connection."""
        if self._connection:
            self._connection.close()
            self._connection = None

    def __del__(self):
        """Ensure connection is closed on deletion."""
        self.close()
