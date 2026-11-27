"""Database migration utilities for ContamCheck persistence."""

from __future__ import annotations

from contamcheck.persistence.database import DatabaseManager, SCHEMA_VERSION


def get_current_schema_version(db_manager: DatabaseManager) -> int:
    """Get the current schema version from the database."""
    conn = db_manager._get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COALESCE(MAX(version), 0) FROM schema_version")
    return cursor.fetchone()[0]


def needs_migration(db_manager: DatabaseManager) -> bool:
    """Check if database needs migration."""
    current = get_current_schema_version(db_manager)
    return current < SCHEMA_VERSION


def run_migrations(db_manager: DatabaseManager) -> list[str]:
    """Run all pending migrations and return list of applied migrations."""
    applied = []
    current = get_current_schema_version(db_manager)
    
    for version in range(current + 1, SCHEMA_VERSION + 1):
        _apply_migration(db_manager, version)
        applied.append(f"migration_v{version}")
    
    return applied


def _apply_migration(db_manager: DatabaseManager, version: int) -> None:
    """Apply a specific migration version."""
    conn = db_manager._get_connection()
    cursor = conn.cursor()
    
    if version == 1:
        # Initial schema - already created in _create_schema
        pass
    # Future migrations would be added here:
    # elif version == 2:
    #     cursor.execute("ALTER TABLE runs ADD COLUMN new_column TEXT DEFAULT ''")
    # elif version == 3:
    #     cursor.execute("CREATE INDEX idx_new ON table(column)")
    
    # Update version
    cursor.execute(
        "INSERT OR REPLACE INTO schema_version (version, applied_at) VALUES (?, ?)",
        (version, datetime.now().isoformat())
    )
    conn.commit()


def create_test_database(tmp_path) -> DatabaseManager:
    """Create a database manager for testing with a temporary database."""
    from contamcheck.persistence.database import get_db_path_for_testing
    db_path = get_db_path_for_testing(tmp_path)
    return DatabaseManager(db_path)


def reset_database(db_manager: DatabaseManager) -> None:
    """Reset database by dropping all tables and recreating schema."""
    conn = db_manager._get_connection()
    cursor = conn.cursor()
    
    # Drop all tables
    cursor.execute("DROP TABLE IF EXISTS messages")
    cursor.execute("DROP TABLE IF EXISTS conversations")
    cursor.execute("DROP TABLE IF EXISTS runs")
    cursor.execute("DROP TABLE IF EXISTS schema_version")
    conn.commit()
    
    # Recreate schema
    db_manager._create_schema(conn)
    conn.commit()


from datetime import datetime
import uuid

__all__ = [
    "get_current_schema_version",
    "needs_migration",
    "run_migrations",
    "create_test_database",
    "reset_database",
]