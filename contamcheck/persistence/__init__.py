"""ContamCheck Persistence Layer.

Provides SQLite-based persistence for experiment runs, conversations, and audit history.
"""

from __future__ import annotations

from contamcheck.persistence.database import (
    DatabaseManager,
    get_database_manager,
    close_database_manager,
    get_db_path,
    get_db_path_for_testing,
    SCHEMA_VERSION,
    DB_FILE_NAME,
    create_test_database,
    reset_database,
)

from contamcheck.persistence.models import (
    RunType,
    RunStatus,
    RunRecord,
    ConversationRecord,
    MessageRecord,
    json_dumps,
    json_loads,
    create_config_snapshot,
    create_generation_metadata,
    create_audit_report_json,
    parse_config_snapshot,
    parse_generation_metadata,
    parse_audit_report,
    parse_conversation_messages,
    parse_messages,
)

from contamcheck.persistence.repository import (
    ExperimentStore,
    get_experiment_store,
    close_experiment_store,
)

from contamcheck.persistence.migrations import (
    get_current_schema_version,
    needs_migration,
    run_migrations,
    create_test_database,
    reset_database,
)

__all__ = [
    # Database
    "DatabaseManager",
    "get_database_manager",
    "close_database_manager",
    "get_db_path",
    "get_db_path_for_testing",
    "create_test_database",
    "reset_database",
    "SCHEMA_VERSION",
    "DB_FILE_NAME",
    # Models
    "RunType",
    "RunStatus",
    "RunRecord",
    "ConversationRecord",
    "MessageRecord",
    "json_dumps",
    "json_loads",
    "create_config_snapshot",
    "create_generation_metadata",
    "create_audit_report_json",
    "parse_config_snapshot",
    "parse_generation_metadata",
    "parse_audit_report",
    "parse_conversation_messages",
    "parse_messages",
    # Repository
    "ExperimentStore",
    "get_experiment_store",
    "close_experiment_store",
    # Migrations
    "get_current_schema_version",
    "needs_migration",
    "run_migrations",
    "create_test_database",
    "reset_database",
]