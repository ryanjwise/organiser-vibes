"""Database operations for the Routines app."""

from datetime import datetime, timedelta
from typing import Optional

from organiser.apps.routines.models import (
    DEFAULT_CLEANUP_DAYS,
    DEFAULT_EXECUTION_NAME_FORMAT,
)
from organiser.core.database import Database


class RoutinesDatabase:
    """Database operations for routines, tasks, executions, and items."""

    def __init__(self, db_path: str = "data/organiser.db"):
        """Initialize the routines database.

        Args:
            db_path: Path to the SQLite database file.
        """
        self.db = Database(db_path)
        self._create_schema()

    def _create_schema(self) -> None:
        """Create the database schema if it doesn't exist."""
        with self.db.transaction() as conn:
            # Routines table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS routines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT,
                    is_favorite BOOLEAN DEFAULT FALSE,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Tasks table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS routine_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    routine_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    type TEXT DEFAULT 'checkbox' CHECK (type IN ('checkbox', 'counter')),
                    task_order INTEGER NOT NULL,
                    counter_target INTEGER DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (routine_id) REFERENCES routines(id) ON DELETE CASCADE
                )
            """)

            # Executions table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS routine_executions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    routine_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    is_locked BOOLEAN DEFAULT FALSE,
                    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    completed_at DATETIME,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (routine_id) REFERENCES routines(id) ON DELETE CASCADE
                )
            """)

            # Execution items table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS routine_execution_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    execution_id INTEGER NOT NULL,
                    task_id INTEGER NOT NULL,
                    status TEXT DEFAULT 'pending' CHECK (status IN ('pending', 'done', 'skipped')),
                    counter_value INTEGER DEFAULT 0,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (execution_id) REFERENCES routine_executions(id) ON DELETE CASCADE,
                    FOREIGN KEY (task_id) REFERENCES routine_tasks(id) ON DELETE CASCADE
                )
            """)

            # Indexes
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_routine_tasks_routine_id
                ON routine_tasks(routine_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_routine_tasks_order
                ON routine_tasks(routine_id, task_order)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_routine_executions_routine_id
                ON routine_executions(routine_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_routine_executions_started_at
                ON routine_executions(started_at)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_routine_execution_items_execution_id
                ON routine_execution_items(execution_id)
            """)

    # ========================================================================
    # Routine CRUD
    # ========================================================================

    def create_routine(
        self,
        name: str,
        description: Optional[str] = None,
        is_favorite: bool = False,
    ) -> int:
        """Create a new routine.

        Returns:
            The ID of the created routine.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                INSERT INTO routines (name, description, is_favorite)
                VALUES (?, ?, ?)
                """,
                (name, description, is_favorite),
            )
            return cursor.lastrowid

    def get_routine(self, routine_id: int) -> Optional[dict]:
        """Get a routine by ID.

        Returns:
            Routine data as a dict, or None if not found.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                "SELECT * FROM routines WHERE id = ?",
                (routine_id,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def update_routine(self, routine_id: int, **fields) -> bool:
        """Update a routine.

        Args:
            routine_id: The routine ID to update.
            **fields: Fields to update (name, description, is_favorite).

        Returns:
            True if the routine was updated, False if not found.
        """
        if not fields:
            return False

        allowed_fields = {"name", "description", "is_favorite"}
        update_fields = {k: v for k, v in fields.items() if k in allowed_fields}

        if not update_fields:
            return False

        update_fields["updated_at"] = datetime.now().isoformat()

        set_clause = ", ".join(f"{k} = ?" for k in update_fields)
        values = list(update_fields.values()) + [routine_id]

        with self.db.transaction() as conn:
            cursor = conn.execute(
                f"UPDATE routines SET {set_clause} WHERE id = ?",
                values,
            )
            return cursor.rowcount > 0

    def delete_routine(self, routine_id: int) -> bool:
        """Delete a routine and all associated data.

        Returns:
            True if deleted, False if not found.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM routines WHERE id = ?",
                (routine_id,),
            )
            return cursor.rowcount > 0

    def get_all_routines(self) -> list[dict]:
        """Get all routines with stats, favorites first.

        Returns:
            List of routines with task_count and active_execution_count.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute("""
                SELECT
                    r.*,
                    COALESCE(tc.task_count, 0) as task_count,
                    COALESCE(ec.active_execution_count, 0) as active_execution_count
                FROM routines r
                LEFT JOIN (
                    SELECT routine_id, COUNT(*) as task_count
                    FROM routine_tasks
                    GROUP BY routine_id
                ) tc ON r.id = tc.routine_id
                LEFT JOIN (
                    SELECT routine_id, COUNT(*) as active_execution_count
                    FROM routine_executions
                    WHERE completed_at IS NULL
                    GROUP BY routine_id
                ) ec ON r.id = ec.routine_id
                ORDER BY r.is_favorite DESC, r.name ASC
            """)
            return [dict(row) for row in cursor.fetchall()]

    def toggle_favorite(self, routine_id: int) -> bool:
        """Toggle the favorite status of a routine.

        Returns:
            True if updated, False if not found.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE routines
                SET is_favorite = NOT is_favorite,
                    updated_at = ?
                WHERE id = ?
                """,
                (datetime.now().isoformat(), routine_id),
            )
            return cursor.rowcount > 0

    # ========================================================================
    # Task CRUD
    # ========================================================================

    def create_task(
        self,
        routine_id: int,
        name: str,
        task_type: str = "checkbox",
        counter_target: int = 1,
    ) -> int:
        """Create a new task in a routine.

        Args:
            routine_id: The routine to add the task to.
            name: Task name.
            task_type: "checkbox" or "counter".
            counter_target: Target count for counter tasks.

        Returns:
            The ID of the created task.
        """
        with self.db.transaction() as conn:
            # Get the next order value
            cursor = conn.execute(
                """
                SELECT COALESCE(MAX(task_order), -1) + 1 as next_order
                FROM routine_tasks
                WHERE routine_id = ?
                """,
                (routine_id,),
            )
            next_order = cursor.fetchone()["next_order"]

            cursor = conn.execute(
                """
                INSERT INTO routine_tasks (routine_id, name, type, task_order, counter_target)
                VALUES (?, ?, ?, ?, ?)
                """,
                (routine_id, name, task_type, next_order, counter_target),
            )
            return cursor.lastrowid

    def get_task(self, task_id: int) -> Optional[dict]:
        """Get a task by ID.

        Returns:
            Task data as a dict, or None if not found.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                "SELECT * FROM routine_tasks WHERE id = ?",
                (task_id,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def update_task(self, task_id: int, **fields) -> bool:
        """Update a task.

        Returns:
            True if updated, False if not found.
        """
        if not fields:
            return False

        allowed_fields = {"name", "type", "counter_target"}
        update_fields = {k: v for k, v in fields.items() if k in allowed_fields}

        if not update_fields:
            return False

        update_fields["updated_at"] = datetime.now().isoformat()

        set_clause = ", ".join(f"{k} = ?" for k in update_fields)
        values = list(update_fields.values()) + [task_id]

        with self.db.transaction() as conn:
            cursor = conn.execute(
                f"UPDATE routine_tasks SET {set_clause} WHERE id = ?",
                values,
            )
            return cursor.rowcount > 0

    def delete_task(self, task_id: int) -> bool:
        """Delete a task.

        Returns:
            True if deleted, False if not found.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM routine_tasks WHERE id = ?",
                (task_id,),
            )
            return cursor.rowcount > 0

    def get_tasks_by_routine(self, routine_id: int) -> list[dict]:
        """Get all tasks for a routine, ordered by task_order.

        Returns:
            List of tasks in order.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                SELECT * FROM routine_tasks
                WHERE routine_id = ?
                ORDER BY task_order ASC
                """,
                (routine_id,),
            )
            return [dict(row) for row in cursor.fetchall()]

    def reorder_task(self, task_id: int, new_order: int) -> bool:
        """Move a task to a new position.

        Args:
            task_id: The task to move.
            new_order: The new position (0-indexed).

        Returns:
            True if reordered successfully.
        """
        with self.db.transaction() as conn:
            # Get the task and its routine
            cursor = conn.execute(
                "SELECT routine_id, task_order FROM routine_tasks WHERE id = ?",
                (task_id,),
            )
            row = cursor.fetchone()
            if not row:
                return False

            routine_id = row["routine_id"]
            old_order = row["task_order"]

            if old_order == new_order:
                return True

            # Shift other tasks
            if new_order > old_order:
                # Moving down: shift items between old and new positions up
                conn.execute(
                    """
                    UPDATE routine_tasks
                    SET task_order = task_order - 1
                    WHERE routine_id = ? AND task_order > ? AND task_order <= ?
                    """,
                    (routine_id, old_order, new_order),
                )
            else:
                # Moving up: shift items between new and old positions down
                conn.execute(
                    """
                    UPDATE routine_tasks
                    SET task_order = task_order + 1
                    WHERE routine_id = ? AND task_order >= ? AND task_order < ?
                    """,
                    (routine_id, new_order, old_order),
                )

            # Set the task's new position
            conn.execute(
                "UPDATE routine_tasks SET task_order = ? WHERE id = ?",
                (new_order, task_id),
            )

            return True

    # ========================================================================
    # Execution CRUD
    # ========================================================================

    def create_execution(
        self,
        routine_id: int,
        name: Optional[str] = None,
    ) -> int:
        """Create a new execution of a routine.

        This also creates execution items for all tasks in the routine.

        Args:
            routine_id: The routine to execute.
            name: Optional name (defaults to timestamp YYMMDD-HH:MM).

        Returns:
            The ID of the created execution.
        """
        if name is None:
            name = datetime.now().strftime(DEFAULT_EXECUTION_NAME_FORMAT)

        with self.db.transaction() as conn:
            # Create execution
            cursor = conn.execute(
                """
                INSERT INTO routine_executions (routine_id, name)
                VALUES (?, ?)
                """,
                (routine_id, name),
            )
            execution_id = cursor.lastrowid

            # Create execution items for all tasks
            cursor = conn.execute(
                """
                SELECT id FROM routine_tasks
                WHERE routine_id = ?
                ORDER BY task_order ASC
                """,
                (routine_id,),
            )
            tasks = cursor.fetchall()

            for task in tasks:
                conn.execute(
                    """
                    INSERT INTO routine_execution_items (execution_id, task_id)
                    VALUES (?, ?)
                    """,
                    (execution_id, task["id"]),
                )

            return execution_id

    def get_execution(self, execution_id: int) -> Optional[dict]:
        """Get an execution by ID.

        Returns:
            Execution data as a dict, or None if not found.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                "SELECT * FROM routine_executions WHERE id = ?",
                (execution_id,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def update_execution(self, execution_id: int, **fields) -> bool:
        """Update an execution.

        Returns:
            True if updated, False if not found.
        """
        if not fields:
            return False

        allowed_fields = {"name", "is_locked"}
        update_fields = {k: v for k, v in fields.items() if k in allowed_fields}

        if not update_fields:
            return False

        update_fields["updated_at"] = datetime.now().isoformat()

        set_clause = ", ".join(f"{k} = ?" for k in update_fields)
        values = list(update_fields.values()) + [execution_id]

        with self.db.transaction() as conn:
            cursor = conn.execute(
                f"UPDATE routine_executions SET {set_clause} WHERE id = ?",
                values,
            )
            return cursor.rowcount > 0

    def delete_execution(self, execution_id: int, force: bool = False) -> bool:
        """Delete an execution.

        Args:
            execution_id: The execution to delete.
            force: If True, delete even if locked.

        Returns:
            True if deleted, False if not found or locked.
        """
        with self.db.transaction() as conn:
            if not force:
                # Check if locked
                cursor = conn.execute(
                    "SELECT is_locked FROM routine_executions WHERE id = ?",
                    (execution_id,),
                )
                row = cursor.fetchone()
                if row and row["is_locked"]:
                    return False

            cursor = conn.execute(
                "DELETE FROM routine_executions WHERE id = ?",
                (execution_id,),
            )
            return cursor.rowcount > 0

    def complete_execution(self, execution_id: int) -> bool:
        """Mark an execution as complete.

        Returns:
            True if updated, False if not found.
        """
        with self.db.transaction() as conn:
            now = datetime.now().isoformat()
            cursor = conn.execute(
                """
                UPDATE routine_executions
                SET completed_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (now, now, execution_id),
            )
            return cursor.rowcount > 0

    def get_active_executions(self) -> list[dict]:
        """Get all active (not completed) executions with progress.

        Returns:
            List of executions with routine_name and progress_percent.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute("""
                SELECT
                    e.*,
                    r.name as routine_name,
                    COALESCE(progress.percent, 0.0) as progress_percent
                FROM routine_executions e
                JOIN routines r ON e.routine_id = r.id
                LEFT JOIN (
                    SELECT
                        execution_id,
                        CASE
                            WHEN COUNT(*) - SUM(CASE WHEN status = 'skipped' THEN 1 ELSE 0 END) = 0 THEN 100.0
                            ELSE (SUM(CASE WHEN status = 'done' THEN 1 ELSE 0 END) * 100.0) /
                                 (COUNT(*) - SUM(CASE WHEN status = 'skipped' THEN 1 ELSE 0 END))
                        END as percent
                    FROM routine_execution_items
                    GROUP BY execution_id
                ) progress ON e.id = progress.execution_id
                WHERE e.completed_at IS NULL
                ORDER BY e.started_at DESC
            """)
            return [dict(row) for row in cursor.fetchall()]

    def get_execution_history(
        self,
        routine_id: int,
        limit: int = 50,
    ) -> list[dict]:
        """Get execution history for a routine.

        Args:
            routine_id: The routine to get history for.
            limit: Maximum number of executions to return.

        Returns:
            List of executions, newest first.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                SELECT * FROM routine_executions
                WHERE routine_id = ?
                ORDER BY started_at DESC
                LIMIT ?
                """,
                (routine_id, limit),
            )
            return [dict(row) for row in cursor.fetchall()]

    def get_active_execution_count(self, routine_id: int) -> int:
        """Count active executions for a routine.

        Returns:
            Number of active (not completed) executions.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                SELECT COUNT(*) as count FROM routine_executions
                WHERE routine_id = ? AND completed_at IS NULL
                """,
                (routine_id,),
            )
            return cursor.fetchone()["count"]

    def get_most_recent_active_execution(self, routine_id: int) -> dict | None:
        """Get the most recent active execution for a routine.

        Args:
            routine_id: The routine to get execution for.

        Returns:
            The execution dict, or None if no active execution.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                SELECT * FROM routine_executions
                WHERE routine_id = ? AND completed_at IS NULL
                ORDER BY started_at DESC
                LIMIT 1
                """,
                (routine_id,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    # ========================================================================
    # Execution Item Operations
    # ========================================================================

    def get_execution_items(self, execution_id: int) -> list[dict]:
        """Get all items for an execution with task info.

        Returns:
            List of items with task_name, task_type, counter_target, task_order.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                SELECT
                    ei.*,
                    t.name as task_name,
                    t.type as task_type,
                    t.counter_target,
                    t.task_order
                FROM routine_execution_items ei
                JOIN routine_tasks t ON ei.task_id = t.id
                WHERE ei.execution_id = ?
                ORDER BY t.task_order ASC
                """,
                (execution_id,),
            )
            return [dict(row) for row in cursor.fetchall()]

    def update_item_status(self, item_id: int, status: str) -> bool:
        """Update an execution item's status.

        Args:
            item_id: The item to update.
            status: New status (pending, done, skipped).

        Returns:
            True if updated, False if not found.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE routine_execution_items
                SET status = ?, updated_at = ?
                WHERE id = ?
                """,
                (status, datetime.now().isoformat(), item_id),
            )
            return cursor.rowcount > 0

    def update_item_counter(self, item_id: int, value: int) -> bool:
        """Update an execution item's counter value.

        Args:
            item_id: The item to update.
            value: New counter value.

        Returns:
            True if updated, False if not found.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE routine_execution_items
                SET counter_value = ?, updated_at = ?
                WHERE id = ?
                """,
                (value, datetime.now().isoformat(), item_id),
            )
            return cursor.rowcount > 0

    def increment_counter(self, item_id: int) -> bool:
        """Increment an item's counter by 1.

        Returns:
            True if updated, False if not found.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE routine_execution_items
                SET counter_value = counter_value + 1, updated_at = ?
                WHERE id = ?
                """,
                (datetime.now().isoformat(), item_id),
            )
            return cursor.rowcount > 0

    def decrement_counter(self, item_id: int) -> bool:
        """Decrement an item's counter by 1 (minimum 0).

        Returns:
            True if updated, False if not found.
        """
        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE routine_execution_items
                SET counter_value = MAX(0, counter_value - 1), updated_at = ?
                WHERE id = ?
                """,
                (datetime.now().isoformat(), item_id),
            )
            return cursor.rowcount > 0

    # ========================================================================
    # Bulk Operations
    # ========================================================================

    def cleanup_old_executions(self, days: int = DEFAULT_CLEANUP_DAYS) -> int:
        """Delete old unlocked executions.

        Args:
            days: Delete executions older than this many days.

        Returns:
            Number of executions deleted.
        """
        cutoff = datetime.now() - timedelta(days=days)

        with self.db.transaction() as conn:
            cursor = conn.execute(
                """
                DELETE FROM routine_executions
                WHERE started_at < ? AND is_locked = FALSE
                """,
                (cutoff.isoformat(),),
            )
            return cursor.rowcount
