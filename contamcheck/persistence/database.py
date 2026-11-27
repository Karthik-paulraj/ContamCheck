"""Database connection and schema management for ContamCheck persistence."""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Optional

from contamcheck.persistence.models import RunRecord, ConversationRecord, MessageRecord


SCHEMA_VERSION = 1
DB_FILE_NAME = "experiments.db"


def get_db_path() -> Path:
    """Get the database file path."""
    from contamcheck.dashboard.config_store import CONFIG_DIR
    return CONFIG_DIR / DB_FILE_NAME


def get_db_path_for_testing(tmp_path: Path) -> Path:
    """Get a temporary database path for testing."""
    return tmp_path / DB_FILE_NAME


class DatabaseManager:
    """Manages SQLite database connections and schema."""
    
    def __init__(self, db_path: Optional[Path] = None):
        self._db_path = db_path or get_db_path()
        self._local = threading.local()
        self._init_db()
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get thread-local database connection."""
        if not hasattr(self._local, "connection") or self._local.connection is None:
            conn = sqlite3.connect(
                str(self._db_path),
                check_same_thread=False,
                timeout=30.0,
            )
            conn.row_factory = sqlite3.Row
            # Enable foreign keys
            conn.execute("PRAGMA foreign_keys = ON")
            # Better concurrency
            conn.execute("PRAGMA journal_mode = WAL")
            conn.execute("PRAGMA synchronous = NORMAL")
            self._local.connection = conn
        return self._local.connection
    
    def close(self) -> None:
        """Close thread-local connection."""
        if hasattr(self._local, "connection") and self._local.connection is not None:
            self._local.connection.close()
            self._local.connection = None
    
    def _init_db(self) -> None:
        """Initialize database schema."""
        conn = self._get_connection()
        self._create_schema(conn)
        self._run_migrations(conn)
    
    def _create_schema(self, conn: sqlite3.Connection) -> None:
        """Create initial database schema."""
        cursor = conn.cursor()
        
        # Schema version table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS schema_version (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL
            )
        """)
        
        # Runs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY,
                run_type TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                started_at TEXT,
                completed_at TEXT,
                provider TEXT,
                model TEXT,
                config_snapshot TEXT NOT NULL DEFAULT '{}',
                system_prompt TEXT NOT NULL DEFAULT '',
                user_prompt TEXT NOT NULL DEFAULT '',
                response TEXT NOT NULL DEFAULT '',
                response_metadata TEXT NOT NULL DEFAULT '{}',
                audit_report TEXT NOT NULL DEFAULT '{}',
                status_value TEXT NOT NULL DEFAULT 'running',
                error TEXT,
                app_version TEXT NOT NULL DEFAULT '0.1.0',
                pipeline_version TEXT NOT NULL DEFAULT '1.0'
            )
        """)
        
        # Indexes for runs
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_runs_created_at ON runs(created_at DESC)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_runs_type ON runs(run_type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_runs_status ON runs(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_runs_provider_model ON runs(provider, model)")
        
        # Conversations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                conversation_id TEXT PRIMARY KEY,
                run_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                provider TEXT NOT NULL,
                model TEXT NOT NULL,
                system_prompt TEXT NOT NULL DEFAULT '',
                generation_config TEXT NOT NULL DEFAULT '{}',
                messages TEXT NOT NULL DEFAULT '[]',
                FOREIGN KEY (run_id) REFERENCES runs(run_id) ON DELETE SET NULL
            )
        """)
        
        # Indexes for conversations
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_conversations_created_at ON conversations(created_at DESC)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_conversations_provider_model ON conversations(provider, model)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_conversations_run_id ON conversations(run_id)")
        
        # Messages table (optional, for detailed message storage)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                message_id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                metadata TEXT NOT NULL DEFAULT '{}',
                FOREIGN KEY (conversation_id) REFERENCES conversations(conversation_id) ON DELETE CASCADE
            )
        """)
        
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages(timestamp)")
        
        conn.commit()
    
    def _run_migrations(self, conn: sqlite3.Connection) -> None:
        """Run database migrations."""
        cursor = conn.cursor()
        
        # Get current schema version
        cursor.execute("SELECT COALESCE(MAX(version), 0) FROM schema_version")
        current_version = cursor.fetchone()[0]
        
        if current_version < SCHEMA_VERSION:
            # Apply migrations
            for version in range(current_version + 1, SCHEMA_VERSION + 1):
                self._apply_migration(conn, version)
            
            # Update schema version
            cursor.execute(
                "INSERT OR REPLACE INTO schema_version (version, applied_at) VALUES (?, ?)",
                (SCHEMA_VERSION, datetime.now().isoformat())
            )
            conn.commit()
    
    def _apply_migration(self, conn: sqlite3.Connection, version: int) -> None:
        """Apply a specific migration."""
        cursor = conn.cursor()
        
        if version == 1:
            # Initial schema already created in _create_schema
            pass
        # Future migrations would go here
        # elif version == 2:
        #     cursor.execute("ALTER TABLE runs ADD COLUMN new_column TEXT")
    
    @contextmanager
    def transaction(self):
        """Context manager for database transactions."""
        conn = self._get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    
    def execute(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute a query and return cursor."""
        conn = self._get_connection()
        return conn.execute(query, params)
    
    def fetchone(self, query: str, params: tuple = ()) -> Optional[sqlite3.Row]:
        """Execute query and fetch one row."""
        cursor = self.execute(query, params)
        return cursor.fetchone()
    
    def fetchall(self, query: str, params: tuple = ()) -> list[sqlite3.Row]:
        """Execute query and fetch all rows."""
        cursor = self.execute(query, params)
        return cursor.fetchall()


# Global database manager instance
_db_manager: Optional["DatabaseManager"] = None
_db_manager_lock = threading.Lock()


def get_database_manager(db_path: Optional[Path] = None) -> DatabaseManager:
    """Get the global database manager instance."""
    global _db_manager
    with _db_manager_lock:
        if _db_manager is None:
            _db_manager = DatabaseManager(db_path)
        elif db_path is not None and _db_manager._db_path != db_path:
            # Path changed, create new manager
            _db_manager.close()
            _db_manager = DatabaseManager(db_path)
        return _db_manager


def close_database_manager() -> None:
    """Close the global database manager."""
    global _db_manager
    with _db_manager_lock:
        if _db_manager is not None:
            _db_manager.close()
            _db_manager = None


# ──────────────────────────────────────────────────────────────
# Test utilities
# ──────────────────────────────────────────────────────────────

def create_test_database(tmp_path) -> "DatabaseManager":
    """Create a database manager for testing with a temporary database."""
    db_path = get_db_path_for_testing(tmp_path)
    return DatabaseManager(db_path)


def reset_database(db_manager: "DatabaseManager") -> None:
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


# Import required modules
from datetime import datetime
import threading


__all__ = [
    "DatabaseManager",
    "get_database_manager",
    "close_database_manager",
    "get_db_path",
    "get_db_path_for_testing",
    "create_test_database",
    "reset_database",
    "SCHEMA_VERSION",
    "DB_FILE_NAME",
]