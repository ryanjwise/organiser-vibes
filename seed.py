#!/usr/bin/env python3
"""Seed script to populate the database with test data.

Usage:
    python seed.py              # Seed with default sample data
    python seed.py --clear      # Clear only [TEST] entries
    python seed.py --count 50   # Create 50 random test todos
    python seed.py --clear --count 20  # Clear test entries, then create 20 new ones

All seeded todos are prefixed with [TEST] in the title for easy identification.
"""

import argparse
import random
from pathlib import Path

from organiser.apps.todos.database import TodoDatabase


# Prefix for test entries
TEST_PREFIX = "[TEST]"

# Sample test data
SAMPLE_TODOS = [
    {
        "title": "Review code for authentication module",
        "description": "Check the new JWT implementation and ensure proper error handling",
        "status": "in_progress",
    },
    {
        "title": "Write unit tests for API endpoints",
        "description": "Cover all edge cases for user registration and login endpoints",
        "status": "pending",
    },
    {
        "title": "Update documentation",
        "description": "Add API documentation for the new features and update README",
        "status": "pending",
    },
    {
        "title": "Fix bug in todo deletion",
        "description": "Investigate and fix the issue where todos aren't being deleted properly",
        "status": "completed",
    },
    {
        "title": "Implement search functionality",
        "description": "Add full-text search across todo titles and descriptions",
        "status": "in_progress",
    },
    {
        "title": "Database migration",
        "description": "Create migration script for the new schema changes",
        "status": "pending",
    },
    {
        "title": "Set up CI/CD pipeline",
        "description": "Configure GitHub Actions for automated testing and deployment",
        "status": "completed",
    },
    {
        "title": "Refactor filter bar component",
        "description": "Clean up the code and improve performance",
        "status": "completed",
    },
    {
        "title": "Add vim keybindings",
        "description": "Implement j/k navigation for lists and vim-style shortcuts",
        "status": "in_progress",
    },
    {
        "title": "Design user settings page",
        "description": "Create mockups for user preferences and configuration options",
        "status": "pending",
    },
    {
        "title": "Optimize database queries",
        "description": "Add indexes and optimize slow queries for better performance",
        "status": "pending",
    },
    {
        "title": "Code review with team",
        "description": "Schedule and conduct code review session for recent changes",
        "status": "completed",
    },
]

# Sample titles for random generation
TASK_TITLES = [
    "Review pull request #{}",
    "Update {} documentation",
    "Fix {} bug",
    "Implement {} feature",
    "Refactor {} module",
    "Test {} functionality",
    "Deploy {} to production",
    "Research {} options",
    "Design {} interface",
    "Optimize {} performance",
    "Debug {} issue",
    "Plan {} sprint",
    "Meeting about {}",
    "Write {} tests",
    "Clean up {} code",
]

COMPONENTS = [
    "authentication",
    "database",
    "API",
    "frontend",
    "backend",
    "user interface",
    "search",
    "filters",
    "notifications",
    "settings",
    "reports",
    "dashboard",
]

DESCRIPTIONS = [
    "This needs to be done urgently",
    "Low priority task",
    "Part of the Q4 roadmap",
    "Requested by customer",
    "Technical debt cleanup",
    "Performance improvement",
    "Security enhancement",
    "User experience improvement",
    "Code quality improvement",
    None,  # Some todos don't have descriptions
]


def clear_test_entries(db: TodoDatabase) -> None:
    """Clear only test todos (those with [TEST] prefix) from the database.

    Args:
        db: TodoDatabase instance
    """
    # Search for all todos with [TEST] prefix
    test_todos = db.query(search=TEST_PREFIX)

    deleted_count = 0
    for todo in test_todos:
        db.destroy(todo["id"])
        deleted_count += 1

    if deleted_count > 0:
        print(f"Cleared {deleted_count} test entries with {TEST_PREFIX} prefix")
    else:
        print(f"No test entries found with {TEST_PREFIX} prefix")


def seed_sample_data(db: TodoDatabase) -> None:
    """Seed database with predefined sample data.

    All todos are prefixed with [TEST] for easy identification.

    Args:
        db: TodoDatabase instance
    """
    print("Seeding database with sample data...")
    for todo in SAMPLE_TODOS:
        db.create(
            title=f"{TEST_PREFIX} {todo['title']}",
            description=todo["description"],
            status=todo["status"],
        )
    print(f"Created {len(SAMPLE_TODOS)} test todos")


def seed_random_data(db: TodoDatabase, count: int) -> None:
    """Seed database with random test data.

    All todos are prefixed with [TEST] for easy identification.

    Args:
        db: TodoDatabase instance
        count: Number of random todos to create
    """
    print(f"Seeding database with {count} random test todos...")
    statuses = ["pending", "in_progress", "completed"]

    for i in range(count):
        title_template = random.choice(TASK_TITLES)
        component = random.choice(COMPONENTS)
        title = f"{TEST_PREFIX} {title_template.format(component)}"

        description = random.choice(DESCRIPTIONS)
        status = random.choice(statuses)

        db.create(title=title, description=description, status=status)

    print(f"Created {count} random test todos")


def show_stats(db: TodoDatabase) -> None:
    """Display database statistics.

    Args:
        db: TodoDatabase instance
    """
    todos = db.get_all()
    stats = db.count_by_status()

    print("\n" + "=" * 50)
    print("DATABASE STATISTICS")
    print("=" * 50)
    print(f"Total todos: {len(todos)}")
    print(f"  Pending: {stats.get('pending', 0)}")
    print(f"  In Progress: {stats.get('in_progress', 0)}")
    print(f"  Completed: {stats.get('completed', 0)}")
    print("=" * 50 + "\n")


def main():
    """Main seed script entry point."""
    parser = argparse.ArgumentParser(
        description="Seed the todo database with test data"
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Clear only [TEST] entries (does not seed new data)",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=None,
        help="Number of random todos to generate (if omitted and not --clear, uses sample data)",
    )
    parser.add_argument(
        "--db-path",
        type=str,
        default="data/organiser.db",
        help="Path to the database file (default: data/organiser.db)",
    )

    args = parser.parse_args()

    # Ensure data directory exists
    db_path = Path(args.db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Initialize database
    db = TodoDatabase(args.db_path)

    # Clear test entries if requested
    if args.clear:
        clear_test_entries(db)
        # If only --clear was specified (no count), don't seed
        if args.count is None:
            show_stats(db)
            return

    # Seed with data if requested or if no --clear was specified
    if args.count is not None:
        # User specified a count
        if args.count > 0:
            seed_random_data(db, args.count)
    elif not args.clear:
        # No --clear and no --count, use default sample data
        seed_sample_data(db)

    # Show statistics
    show_stats(db)


if __name__ == "__main__":
    main()
