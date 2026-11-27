"""High-level repository/store for ContamCheck experiment persistence."""

from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from uuid import uuid4

from contamcheck.persistence.database import DatabaseManager, get_database_manager
from contamcheck.persistence.models import (
    RunRecord,
    RunType,
    RunStatus,
    ConversationRecord,
    MessageRecord,
    create_config_snapshot,
    create_generation_metadata,
    create_audit_report_json,
    parse_config_snapshot,
    parse_generation_metadata,
    parse_audit_report,
    parse_conversation_messages,
    parse_messages,
)
from contamcheck.models.config import AuditConfig
from contamcheck.models.report import ContaminationReport
from contamcheck.utils.serialization import to_dict, from_dict


class ExperimentStore:
    """High-level store for experiment persistence operations."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self._db = db_manager or get_database_manager()

    # ------------------------------------------------------------------ Run Operations
    def create_run(
        self,
        run_type: str = "model_interaction",
        provider: str = "",
        model: str = "",
        config_snapshot: str = "{}",
        system_prompt: str = "",
        user_prompt: str = "",
        provider_name: str = "",
        model_name: str = "",
    ) -> str:
        """Create a new run record and return its ID."""
        run_id = str(uuid4())
        now = datetime.now().isoformat()

        with self._db.transaction() as conn:
            conn.execute("""
                INSERT INTO runs (
                    run_id, run_type, status, created_at, started_at,
                    provider, model, config_snapshot, system_prompt, user_prompt,
                    response, response_metadata, audit_report, status_value
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                run_id,
                run_type,
                "running",
                now,
                now,
                provider,
                model,
                config_snapshot,
                system_prompt,
                user_prompt,
                "",
                "{}",
                "{}",
                "running",
            ))

        return run_id

    def start_run(self, run_id: str) -> None:
        """Mark a run as started."""
        with self._db.transaction() as conn:
            conn.execute(
                "UPDATE runs SET started_at = ?, status = 'running', status_value = 'running' WHERE run_id = ?",
                (datetime.now().isoformat(), run_id)
            )

    def complete_run(
        self,
        run_id: str,
        response: str = "",
        response_metadata: str = "{}",
        audit_report: str = "{}",
        error: Optional[str] = None,
    ) -> None:
        """Mark a run as completed."""
        now = datetime.now().isoformat()
        status = "failed" if error else "completed"

        with self._db.transaction() as conn:
            conn.execute("""
                UPDATE runs SET
                    completed_at = ?,
                    status = ?,
                    status_value = ?,
                    response = ?,
                    response_metadata = ?,
                    audit_report = ?,
                    error = ?
                WHERE run_id = ?
            """, (
                datetime.now().isoformat(),
                status,
                status,
                response,
                response_metadata,
                audit_report,
                error,
                run_id,
            ))

    def get_run(self, run_id: str) -> Optional[dict]:
        """Get a run by ID."""
        row = self._db.fetchone("SELECT * FROM runs WHERE run_id = ?", (run_id,))
        return dict(row) if row else None

    def delete_run(self, run_id: str) -> bool:
        """Delete a run and associated conversations."""
        with self._db.transaction() as conn:
            conn.execute("DELETE FROM conversations WHERE run_id = ?", (run_id,))
            cursor = conn.execute("DELETE FROM runs WHERE run_id = ?", (run_id,))
            return cursor.rowcount > 0

    def update_run(self, run_id: str, **kwargs) -> bool:
        """Update run fields."""
        allowed = {
            "provider", "model", "config_snapshot", "system_prompt",
            "user_prompt", "response", "response_metadata", "audit_report",
            "status", "status_value", "error"
        }
        fields = [k for k in kwargs if k in allowed]
        if not fields:
            return False

        set_clause = ", ".join(f"{f} = ?" for f in fields)
        params = [kwargs[f] for f in fields]
        params.append(run_id)

        with self._db.transaction() as conn:
            cursor = conn.execute(
                f"UPDATE runs SET {set_clause} WHERE run_id = ?",
                tuple(params)
            )
            return cursor.rowcount > 0

    def list_runs(
        self,
        run_type: Optional[str] = None,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> list[dict]:
        """List runs with optional filtering."""
        query = "SELECT * FROM runs WHERE 1=1"
        params = []

        if run_type:
            query += " AND run_type = ?"
            params.append(run_type)
        if provider:
            query += " AND provider = ?"
            params.append(provider)
        if model:
            query += " AND model = ?"
            params.append(model)
        if status:
            query += " AND status = ?"
            params.append(status)
        if date_from:
            query += " AND created_at >= ?"
            params.append(date_from)
        if date_to:
            query += " AND created_at <= ?"
            params.append(date_to)

        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = self._db.fetchall(query, tuple(params))
        return [dict(row) for row in rows]

    def count_runs(
        self,
        run_type: Optional[str] = None,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        status: Optional[str] = None,
    ) -> int:
        """Count runs with optional filtering."""
        query = "SELECT COUNT(*) FROM runs WHERE 1=1"
        params = []

        if run_type:
            query += " AND run_type = ?"
            params.append(run_type)
        if provider:
            query += " AND provider = ?"
            params.append(provider)
        if model:
            query += " AND model = ?"
            params.append(model)
        if status:
            query += " AND status = ?"
            params.append(status)

        row = self._db.fetchone(query, tuple(params))
        return row[0] if row else 0

    def clear_all_runs(self) -> int:
        """Delete all runs and conversations. Returns count of deleted runs."""
        with self._db.transaction() as conn:
            conn.execute("DELETE FROM conversations")
            cursor = conn.execute("DELETE FROM runs")
            return cursor.rowcount

    # ------------------------------------------------------------------ Conversation Operations
    def create_conversation(
        self,
        provider: str,
        model: str,
        system_prompt: str = "You are a helpful AI assistant.",
        generation_config: str = "{}",
        run_id: Optional[str] = None,
    ) -> str:
        """Create a new conversation."""
        conv_id = str(uuid4())
        now = datetime.now().isoformat()

        with self._db.transaction() as conn:
            conn.execute("""
                INSERT INTO conversations (
                    conversation_id, run_id, created_at, updated_at,
                    provider, model, system_prompt, generation_config, messages
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                conv_id,
                run_id,
                datetime.now().isoformat(),
                datetime.now().isoformat(),
                provider,
                model,
                system_prompt,
                "{}",
                "[]",
            ))
        return conv_id

    def get_conversation(self, conversation_id: str) -> Optional[dict]:
        """Get a conversation by ID."""
        row = self._db.fetchone(
            "SELECT * FROM conversations WHERE conversation_id = ?",
            (conversation_id,)
        )
        return dict(row) if row else None

    def get_conversation_with_messages(self, conversation_id: str) -> Optional[dict]:
        """Get a conversation with its messages."""
        conv = self.get_conversation(conversation_id)
        if not conv:
            return None

        messages = self.get_messages(conversation_id)
        conv["messages"] = messages
        return conv

    def list_conversations(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        run_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        """List conversations with optional filtering."""
        query = "SELECT * FROM conversations WHERE 1=1"
        params = []

        if provider:
            query += " AND provider = ?"
            params.append(provider)
        if model:
            query += " AND model = ?"
            params.append(model)
        if run_id:
            query += " AND run_id = ?"
            params.append(run_id)

        query += " ORDER BY updated_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = self._db.fetchall(query, tuple(params))
        return [dict(row) for row in rows]

    def update_conversation(
        self,
        conversation_id: str,
        **kwargs
    ) -> bool:
        """Update conversation fields."""
        allowed = {"provider", "model", "system_prompt", "generation_config", "messages", "updated_at"}
        fields = [k for k in kwargs if k in allowed]
        if not fields:
            return False

        set_clause = ", ".join(f"{f} = ?" for f in fields)
        params = [kwargs[f] for f in fields]
        params.append(conversation_id)

        with self._db.transaction() as conn:
            cursor = conn.execute(
                f"UPDATE conversations SET {set_clause}, updated_at = ? WHERE conversation_id = ?",
                (*params, datetime.now().isoformat(), conversation_id)
            )
            return cursor.rowcount > 0

    def append_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        metadata: Optional[dict] = None,
    ) -> str:
        """Add a message to a conversation."""
        msg_id = str(uuid4())
        now = datetime.now().isoformat()

        with self._db.transaction() as conn:
            conn.execute("""
                INSERT INTO messages (message_id, conversation_id, role, content, timestamp, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (msg_id, conversation_id, role, content, now, json.dumps(metadata or {})))

        # Also update the conversation's updated_at
        with self._db.transaction() as conn:
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE conversation_id = ?",
                (datetime.now().isoformat(), conversation_id)
            )

        return msg_id

    def get_messages(self, conversation_id: str) -> list[dict]:
        """Get all messages for a conversation."""
        # First try the messages table
        rows = self._db.fetchall(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY timestamp",
            (conversation_id,)
        )
        if rows:
            return [dict(row) for row in rows]

        # Fallback to messages stored in conversations table
        conv = self.get_conversation(conversation_id)
        if conv:
            try:
                return json.loads(conv.get("messages", "[]"))
            except json.JSONDecodeError:
                return []
        return []

    def save_conversation(
        self,
        conversation_id: str,
        messages: list[dict],
        system_prompt: Optional[str] = None,
        generation_config: Optional[dict] = None,
    ) -> bool:
        """Save a full conversation state."""
        updates = {
            "messages": json.dumps(messages),
        }
        if system_prompt is not None:
            updates["system_prompt"] = system_prompt
        if generation_config is not None:
            updates["generation_config"] = json.dumps(generation_config)

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        params = list(updates.values()) + [datetime.now().isoformat()]

        with self._db.transaction() as conn:
            cursor = conn.execute(
                f"UPDATE conversations SET {set_clause}, updated_at = ? WHERE conversation_id = ?",
                (*params, conversation_id)
            )
            return cursor.rowcount > 0

    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation and its messages."""
        with self._db.transaction() as conn:
            conn.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
            cursor = conn.execute("DELETE FROM conversations WHERE conversation_id = ?", (conversation_id,))
            return cursor.rowcount > 0

    # ------------------------------------------------------------------ Message Operations
    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        metadata: Optional[dict] = None,
    ) -> str:
        """Add a message to a conversation."""
        msg_id = str(uuid4())
        now = datetime.now().isoformat()

        with self._db.transaction() as conn:
            conn.execute("""
                INSERT INTO messages (message_id, conversation_id, role, content, timestamp, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (msg_id, conversation_id, role, content, datetime.now().isoformat(), json.dumps(metadata or {})))

        # Also update the conversation's updated_at
        with self._db.transaction() as conn:
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE conversation_id = ?",
                (datetime.now().isoformat(), conversation_id)
            )

        return msg_id

    def get_messages(self, conversation_id: str) -> list[dict]:
        """Get all messages for a conversation."""
        rows = self._db.fetchall(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY timestamp",
            (conversation_id,)
        )
        return [dict(row) for row in rows]

    def save_conversation(
        self,
        conversation_id: str,
        messages: list[dict],
        system_prompt: Optional[str] = None,
        generation_config: Optional[dict] = None,
    ) -> bool:
        """Save a full conversation state."""
        updates = {
            "messages": json.dumps(messages),
        }
        if system_prompt is not None:
            updates["system_prompt"] = system_prompt
        if generation_config is not None:
            updates["generation_config"] = json.dumps(generation_config)

        set_clause = ", ".join(f"{k} = ?" for k in updates)
        params = list(updates.values()) + [datetime.now().isoformat()]

        with self._db.transaction() as conn:
            cursor = conn.execute(
                f"UPDATE conversations SET {set_clause}, updated_at = ? WHERE conversation_id = ?",
                (*params, conversation_id)
            )
            return cursor.rowcount > 0

    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation and its messages."""
        with self._db.transaction() as conn:
            conn.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
            cursor = conn.execute("DELETE FROM conversations WHERE conversation_id = ?", (conversation_id,))
            return cursor.rowcount > 0

    # ---------------------------------------------------------------- High-level Operations for Model Lab & Audits
    def save_model_interaction(
        self,
        provider: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
        response: str,
        generation_config: dict,
        response_metadata: dict,
        conversation_id: Optional[str] = None,
    ) -> str:
        """Save a complete model interaction as a run with conversation."""
        # Create run record
        run_id = str(uuid4())
        now = datetime.now().isoformat()

        config_snapshot = json.dumps({
            "generation_config": generation_config,
            "provider": provider,
            "model": model,
        })

        response_metadata_json = json.dumps(response_metadata)

        with self._db.transaction() as conn:
            conn.execute("""
                INSERT INTO runs (
                    run_id, run_type, status, created_at, started_at, completed_at,
                    provider, model, config_snapshot, system_prompt, user_prompt,
                    response, response_metadata, audit_report, status_value
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                run_id,
                "model_interaction",
                "completed",
                datetime.now().isoformat(),
                datetime.now().isoformat(),
                datetime.now().isoformat(),
                provider,
                model,
                config_snapshot,
                system_prompt,
                user_prompt,
                response,
                response_metadata_json,
                "{}",
                "completed",
            ))

        # Create conversation if not provided
        if conversation_id is None:
            conversation_id = self.create_conversation(
                provider=provider,
                model=model,
                system_prompt=generation_config.get("system_prompt", ""),
                generation_config=json.dumps(generation_config),
            )

        # Save conversation with messages
        messages = [
            {"role": "user", "content": user_prompt, "timestamp": datetime.now().isoformat()},
            {"role": "assistant", "content": response, "timestamp": datetime.now().isoformat()},
        ]
        self.save_conversation(
            conversation_id=conversation_id,
            messages=messages,
            system_prompt=generation_config.get("system_prompt", ""),
            generation_config=generation_config,
        )

        # Link conversation to run
        with self._db.transaction() as conn:
            conn.execute(
                "UPDATE conversations SET run_id = ? WHERE conversation_id = ?",
                (run_id, conversation_id)
            )

        return run_id

    def save_audit_run(
        self,
        audit_config: Any,
        report: Any,
        provider: str,
        model: str,
        started_at: str,
        completed_at: str,
        error: Optional[str] = None,
    ) -> str:
        """Save a completed audit run."""
        from contamcheck.models.config import AuditConfig
        from contamcheck.models.report import ContaminationReport
        from contamcheck.utils.serialization import to_dict

        run_id = str(uuid4())

        config_snapshot = create_config_snapshot(audit_config)
        audit_report_json = create_audit_report_json(report)

        with self._db.transaction() as conn:
            conn.execute("""
                INSERT INTO runs (
                    run_id, run_type, status, created_at, started_at, completed_at,
                    provider, model, config_snapshot, system_prompt, user_prompt,
                    response, response_metadata, audit_report, status_value, error
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                run_id,
                "audit",
                "failed" if error else "completed",
                datetime.now().isoformat(),
                started_at,
                completed_at,
                provider,
                model,
                config_snapshot,
                "",  # system_prompt not used for audits
                "",  # user_prompt not used for audits
                "",  # response not used for audits
                "{}",  # response_metadata not used for audits
                json.dumps(to_dict(report)),
                "completed" if not error else "failed",
                error,
            ))
        return run_id

    def get_run_with_details(self, run_id: str) -> Optional[dict]:
        """Get a run with all associated data."""
        run = self.get_run(run_id)
        if not run:
            return None

        # Get associated conversation if any
        conv_row = self._db.fetchone(
            "SELECT * FROM conversations WHERE run_id = ?",
            (run_id,)
        )
        if conv_row:
            conv = dict(conv_row)
            conv["messages"] = self.get_messages(conv["conversation_id"])
            run["conversation"] = conv

        # Parse JSON fields
        for field in ["config_snapshot", "response_metadata", "audit_report"]:
            if run.get(field):
                try:
                    run[field] = json.loads(run[field])
                except json.JSONDecodeError:
                    pass

        return run

    # Export/Import
    def export_run(self, run_id: str) -> Optional[str]:
        """Export a run as JSON."""
        run = self.get_run_with_details(run_id)
        if not run:
            return None
        return json.dumps(run, indent=2, ensure_ascii=False, default=str)

    def export_runs(
        self,
        run_type: Optional[str] = None,
        limit: int = 100,
    ) -> str:
        """Export multiple runs as JSON array."""
        runs = self.list_runs(run_type=run_type, limit=limit)
        for run in runs:
            for field in ["config_snapshot", "response_metadata", "audit_report"]:
                if run.get(field):
                    try:
                        run[field] = json.loads(run[field])
                    except json.JSONDecodeError:
                        pass
        return json.dumps(runs, indent=2, ensure_ascii=False, default=str)

    def get_statistics(self) -> dict:
        """Get overall statistics."""
        with self._db.transaction() as conn:
            cursor = conn.execute("SELECT COUNT(*) FROM runs")
            total_runs = cursor.fetchone()[0]

            cursor = conn.execute("SELECT COUNT(*) FROM runs WHERE run_type = 'model_interaction'")
            model_interactions = cursor.fetchone()[0]

            cursor = conn.execute("SELECT COUNT(*) FROM runs WHERE run_type = 'audit'")
            audits = cursor.fetchone()[0]

            cursor = conn.execute("SELECT COUNT(*) FROM conversations")
            conversations = cursor.fetchone()[0]

            cursor = conn.execute("""
                SELECT provider, model, COUNT(*) as count
                FROM runs
                GROUP BY provider, model
                ORDER BY count DESC
                LIMIT 10
            """)
            top_models = [dict(row) for row in cursor.fetchall()]

            return {
                "total_runs": total_runs,
                "model_interactions": model_interactions,
                "audits": audits,
                "conversations": conversations,
                "top_models": top_models,
            }


# Global store instance
_experiment_store: Optional["ExperimentStore"] = None
_store_lock = threading.Lock()


def get_experiment_store() -> ExperimentStore:
    """Get the global experiment store instance."""
    global _experiment_store
    with _store_lock:
        if _experiment_store is None:
            _experiment_store = ExperimentStore()
        return _experiment_store


def close_experiment_store() -> None:
    """Close the experiment store."""
    global _experiment_store
    with _store_lock:
        if _experiment_store is not None:
            _experiment_store.close()
            _experiment_store = None


__all__ = [
    "ExperimentStore",
    "get_experiment_store",
    "close_experiment_store",
]