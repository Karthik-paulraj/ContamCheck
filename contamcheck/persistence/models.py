"""Persistence data models for ContamCheck experiment store."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from contamcheck.utils.serialization import to_dict


class RunType(str, Enum):
    """Type of experiment run."""
    MODEL_INTERACTION = "model_interaction"
    AUDIT = "audit"
    EVALUATION = "evaluation"
    BENCHMARK = "benchmark"


class RunStatus(str, Enum):
    """Status of a run."""
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    STOPPED = "stopped"


@dataclass
class RunRecord:
    """A persisted experiment run record."""
    run_id: str = field(default_factory=lambda: str(uuid4()))
    run_type: RunType = RunType.MODEL_INTERACTION
    status: RunStatus = RunStatus.RUNNING
    
    # Timestamps
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    
    # Provider info
    provider: str = ""
    model: str = ""
    
    # Configuration snapshots (JSON strings for reproducibility)
    config_snapshot: str = "{}"  # Full AuditConfig or generation config
    system_prompt: str = ""
    user_prompt: str = ""
    
    # Results
    response: str = ""
    response_metadata: str = "{}"  # GenerationMetadata as JSON
    
    # Audit-specific (for audit runs)
    audit_report: str = "{}"  # ContaminationReport as JSON
    
    # Status
    status_value: RunStatus = RunStatus.RUNNING
    error: Optional[str] = None
    
    # Version info
    app_version: str = "0.1.0"
    pipeline_version: str = "1.0"
    
    def to_dict(self) -> dict:
        return {
            "run_id": self.run_id,
            "run_type": self.run_type.value,
            "status": self.status.value,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "provider": self.provider,
            "model": self.model,
            "config_snapshot": self.config_snapshot,
            "system_prompt": self.system_prompt,
            "user_prompt": self.user_prompt,
            "response": self.response,
            "response_metadata": self.response_metadata,
            "audit_report": self.audit_report,
            "status_value": self.status.value,
            "error": self.error,
            "app_version": self.app_version,
            "pipeline_version": self.pipeline_version,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "RunRecord":
        return cls(
            run_id=data.get("run_id", str(uuid4())),
            run_type=RunType(data.get("run_type", "model_interaction")),
            status=RunStatus(data.get("status", "running")),
            created_at=data.get("created_at", datetime.now().isoformat()),
            started_at=data.get("started_at"),
            completed_at=data.get("completed_at"),
            provider=data.get("provider", ""),
            model=data.get("model", ""),
            config_snapshot=data.get("config_snapshot", "{}"),
            system_prompt=data.get("system_prompt", ""),
            user_prompt=data.get("user_prompt", ""),
            response=data.get("response", ""),
            response_metadata=data.get("response_metadata", "{}"),
            audit_report=data.get("audit_report", "{}"),
            status_value=RunStatus(data.get("status", "running")),
            error=data.get("error"),
            app_version=data.get("app_version", "0.1.0"),
            pipeline_version=data.get("pipeline_version", "1.0"),
        )


@dataclass
class ConversationRecord:
    """A persisted conversation record."""
    conversation_id: str = field(default_factory=lambda: str(uuid4()))
    run_id: Optional[str] = None  # Link to run if part of a run
    
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    # Provider info
    provider: str = ""
    model: str = ""
    
    # Configuration
    system_prompt: str = "You are a helpful AI assistant."
    generation_config: str = "{}"  # Generation config as JSON
    
    # Messages (JSON array of messages)
    messages: str = "[]"
    
    def to_dict(self) -> dict:
        return {
            "conversation_id": self.conversation_id,
            "run_id": self.run_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "provider": self.provider,
            "model": self.model,
            "system_prompt": self.system_prompt,
            "generation_config": self.generation_config,
            "messages": self.messages,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "ConversationRecord":
        return cls(
            conversation_id=data.get("conversation_id", str(uuid4())),
            run_id=data.get("run_id"),
            created_at=data.get("created_at", datetime.now().isoformat()),
            updated_at=data.get("updated_at", datetime.now().isoformat()),
            provider=data.get("provider", ""),
            model=data.get("model", ""),
            system_prompt=data.get("system_prompt", "You are a helpful AI assistant."),
            generation_config=data.get("generation_config", "{}"),
            messages=data.get("messages", "[]"),
        )


@dataclass
class MessageRecord:
    """A persisted message record."""
    message_id: str = field(default_factory=lambda: str(uuid4()))
    conversation_id: str = ""
    
    role: str = ""  # user, assistant, system
    content: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: str = "{}"  # Message metadata as JSON
    
    def to_dict(self) -> dict:
        return {
            "message_id": self.message_id,
            "conversation_id": self.conversation_id,
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp,
            "metadata": self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "MessageRecord":
        return cls(
            message_id=data.get("message_id", str(uuid4())),
            conversation_id=data.get("conversation_id", ""),
            role=data.get("role", ""),
            content=data.get("content", ""),
            timestamp=data.get("timestamp", datetime.now().isoformat()),
            metadata=data.get("metadata", "{}"),
        )


# Helper functions for JSON serialization
def json_dumps(obj: Any) -> str:
    """Serialize to JSON string."""
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), default=str)


def json_loads(s: str) -> Any:
    """Deserialize from JSON string."""
    try:
        return json.loads(s)
    except (json.JSONDecodeError, TypeError):
        return None


def create_config_snapshot(audit_config: Any, generation_config: Optional[dict] = None) -> str:
    """Create a configuration snapshot for reproducibility."""
    from contamcheck.utils.serialization import to_dict
    
    snapshot = {}
    if hasattr(audit_config, "__dataclass_fields__"):
        snapshot["audit_config"] = to_dict(audit_config)
    elif isinstance(audit_config, dict):
        snapshot["audit_config"] = audit_config
    
    if generation_config:
        snapshot["generation_config"] = generation_config
    
    return json_dumps(snapshot)


def create_generation_metadata(metadata: Any) -> str:
    """Serialize generation metadata."""
    if hasattr(metadata, "__dataclass_fields__"):
        from contamcheck.utils.serialization import to_dict
        return json_dumps(to_dict(metadata))
    elif isinstance(metadata, dict):
        return json_dumps(metadata)
    return "{}"


def create_audit_report_json(report: Any) -> str:
    """Serialize audit report."""
    from contamcheck.utils.serialization import to_dict
    return json_dumps(to_dict(report))


def parse_config_snapshot(snapshot: str) -> dict:
    """Parse configuration snapshot."""
    data = json_loads(snapshot)
    return data if isinstance(data, dict) else {}


def parse_generation_metadata(metadata: str) -> dict:
    """Parse generation metadata."""
    data = json_loads(metadata)
    return data if isinstance(data, dict) else {}


def parse_audit_report(report: str) -> dict:
    """Parse audit report."""
    data = json_loads(report)
    return data if isinstance(data, dict) else {}


def parse_conversation_messages(messages: str) -> list:
    """Parse conversation messages."""
    data = json_loads(messages)
    return data if isinstance(data, list) else []


def parse_messages(messages: str) -> list:
    """Parse messages."""
    data = json_loads(messages)
    return data if isinstance(data, list) else []


# Export functions for repository use
__all__ = [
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
]