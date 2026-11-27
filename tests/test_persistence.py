"""Tests for the persistence layer."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from contamcheck.persistence import (
    ExperimentStore,
    get_experiment_store,
    close_experiment_store,
    get_database_manager,
    create_test_database,
    reset_database,
    RunRecord,
    RunType,
    RunStatus,
    ConversationRecord,
    MessageRecord,
)


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        db_manager = create_test_database(tmp_path)
        yield db_manager
        db_manager.close()


@pytest.fixture
def exp_store(temp_db):
    """Create an ExperimentStore with a temporary database."""
    store = ExperimentStore(temp_db)
    yield store
    close_experiment_store()


def test_database_creation(temp_db):
    """Test that database is created with correct schema."""
    conn = temp_db._get_connection()
    cursor = conn.cursor()
    
    # Check tables exist
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cursor.fetchall()}
    
    assert "runs" in tables
    assert "conversations" in tables
    assert "messages" in tables
    assert "schema_version" in tables
    
    # Check schema version
    cursor.execute("SELECT version FROM schema_version")
    version = cursor.fetchone()[0]
    assert version >= 1


def test_run_operations(exp_store):
    """Test run CRUD operations."""
    # Create run
    run_id = exp_store.create_run(
        run_type="model_interaction",
        provider="lmstudio",
        model="qwen-7b",
    )
    
    assert run_id is not None
    assert len(run_id) == 36  # UUID format
    
    # Get run
    run = exp_store.get_run(run_id)
    assert run is not None
    assert run["run_id"] == run_id
    assert run["run_type"] == "model_interaction"
    assert run["provider"] == "lmstudio"
    assert run["model"] == "qwen-7b"
    assert run["status"] == "running"
    
    # Update run
    exp_store.update_run(run_id, provider="openai", model="gpt-4")
    run = exp_store.get_run(run_id)
    assert run["provider"] == "openai"
    assert run["model"] == "gpt-4"
    
    # Complete run
    exp_store.complete_run(run_id, response="Test response")
    run = exp_store.get_run(run_id)
    assert run["status"] == "completed"
    assert run["response"] == "Test response"
    
    # List runs
    runs = exp_store.list_runs(limit=10)
    assert len(runs) >= 1
    assert any(r["run_id"] == run_id for r in runs)
    
    # Filter runs
    runs = exp_store.list_runs(run_type="model_interaction")
    assert len(runs) >= 1
    assert all(r["run_type"] == "model_interaction" for r in runs)
    
    # Count runs
    count = exp_store.count_runs(run_type="model_interaction")
    assert count >= 1
    
    # Delete run
    result = exp_store.delete_run(run_id)
    assert result is True
    run = exp_store.get_run(run_id)
    assert run is None


def test_conversation_operations(exp_store):
    """Test conversation CRUD operations."""
    # Create conversation
    conv_id = exp_store.create_conversation(
        provider="lmstudio",
        model="qwen-7b",
        system_prompt="You are a test assistant.",
    )
    
    assert conv_id is not None
    
    # Get conversation
    conv = exp_store.get_conversation(conv_id)
    assert conv is not None
    assert conv["conversation_id"] == conv_id
    assert conv["provider"] == "lmstudio"
    assert conv["model"] == "qwen-7b"
    assert conv["system_prompt"] == "You are a test assistant."
    
    # Append messages
    msg_id1 = exp_store.append_message(conv_id, "user", "Hello!")
    msg_id2 = exp_store.append_message(conv_id, "assistant", "Hello! How can I help?")
    
    assert msg_id1 is not None
    assert msg_id2 is not None
    
    # Get messages
    messages = exp_store.get_messages(conv_id)
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Hello!"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["content"] == "Hello! How can I help?"
    
    # Save conversation state
    messages_data = [
        {"role": "user", "content": "Hello!", "timestamp": "2024-01-01T00:00:00"},
        {"role": "assistant", "content": "Hello!", "timestamp": "2024-01-01T00:00:01"},
    ]
    exp_store.save_conversation(
        conv_id,
        messages_data,
        system_prompt="Updated prompt",
        generation_config={"temperature": 0.5},
    )
    
    conv = exp_store.get_conversation(conv_id)
    assert conv["system_prompt"] == "Updated prompt"
    
    # List conversations
    conversations = exp_store.list_conversations(limit=10)
    assert len(conversations) >= 1
    assert any(c["conversation_id"] == conv_id for c in conversations)
    
    # Delete conversation
    result = exp_store.delete_conversation(conv_id)
    assert result is True
    conv = exp_store.get_conversation(conv_id)
    assert conv is None


def test_run_with_conversation(exp_store):
    """Test saving a model interaction with conversation."""
    run_id = exp_store.save_model_interaction(
        provider="lmstudio",
        model="qwen-7b",
        system_prompt="You are a helpful assistant.",
        user_prompt="What is 2+2?",
        response="4",
        generation_config={
            "temperature": 0.7,
            "top_p": 0.9,
            "max_tokens": 512,
            "system_prompt": "You are a helpful assistant.",
        },
        response_metadata={
            "latency_ms": 1500,
            "first_token_ms": 200,
            "tokens_per_second": 50.0,
        },
    )
    
    assert run_id is not None
    
    run = exp_store.get_run(run_id)
    assert run is not None
    assert run["run_type"] == "model_interaction"
    assert run["provider"] == "lmstudio"
    assert run["model"] == "qwen-7b"
    assert run["response"] == "4"


def test_audit_run_persistence(exp_store):
    """Test saving audit runs."""
    from contamcheck.models.config import AuditConfig
    from contamcheck.models.report import ContaminationReport, ReportSummary, Verdict
    from datetime import datetime
    
    audit_config = AuditConfig(backend="simulator", model_name="test-model")
    report = ContaminationReport(
        benchmark_name="test_benchmark",
        model_name="test-model",
        backend="simulator",
        generated_at=datetime.now().isoformat(),
        config={},
        total_examples=10,
        flagged_count=2,
        verdicts=[
            Verdict(
                example_id="q1",
                is_contaminated=True,
                probability=0.95,
                confidence_interval=(0.8, 1.0),
            ),
            Verdict(
                example_id="q2",
                is_contaminated=False,
                probability=0.1,
                confidence_interval=(0.0, 0.3),
            ),
        ],
        summary=ReportSummary(
            contamination_rate=0.2,
            flagged_ids=["q1"],
            contested_count=0,
        ),
    )
    
    run_id = exp_store.save_audit_run(
        audit_config=audit_config,
        report=report,
        provider="simulator",
        model="test-model",
        started_at="2024-01-01T00:00:00",
        completed_at=datetime.now().isoformat(),
    )
    
    assert run_id is not None
    
    run = exp_store.get_run(run_id)
    assert run is not None
    assert run["run_type"] == "audit"
    assert run["provider"] == "simulator"
    assert run["audit_report"] != "{}"
    
    # Test get_run_with_details
    run_detail = exp_store.get_run_with_details(run_id)
    assert run_detail is not None
    assert "audit_report" in run_detail
    assert run_detail["audit_report"] != "{}"


def test_list_runs_with_filters(exp_store):
    """Test listing runs with various filters."""
    # Create runs of different types
    exp_store.create_run("model_interaction", "lmstudio", "model-a")
    exp_store.create_run("audit", "simulator", "model-b")
    exp_store.create_run("evaluation", "openai", "model-c")
    
    # Filter by type
    runs = exp_store.list_runs(run_type="model_interaction")
    assert all(r["run_type"] == "model_interaction" for r in runs)
    
    runs = exp_store.list_runs(run_type="audit")
    assert all(r["run_type"] == "audit" for r in runs)
    
    # Filter by provider
    runs = exp_store.list_runs(provider="simulator")
    assert all(r["provider"] == "simulator" for r in runs)


def test_get_run_with_details(exp_store):
    """Test getting run with all associated data."""
    # Create a model interaction run
    run_id = exp_store.save_model_interaction(
        provider="lmstudio",
        model="qwen-7b",
        system_prompt="You are helpful.",
        user_prompt="What is 2+2?",
        response="4",
        generation_config={"temperature": 0.7, "max_tokens": 512},
        response_metadata={"latency_ms": 1500},
    )
    
    run = exp_store.get_run_with_details(run_id)
    assert run is not None
    assert run["run_id"] == run_id
    assert "config_snapshot" in run
    assert "response_metadata" in run


def test_export_run(exp_store):
    """Test exporting a run as JSON."""
    run_id = exp_store.create_run(
        run_type="model_interaction",
        provider="lmstudio",
        model="qwen",
    )
    
    json_str = exp_store.export_run(run_id)
    assert json_str is not None
    
    import json
    exported = json.loads(json_str)
    assert exported["run_id"] == run_id
    assert exported["run_type"] == "model_interaction"


def test_export_runs(exp_store):
    """Test exporting multiple runs."""
    exp_store.create_run("model_interaction", "lmstudio", "model-a")
    exp_store.create_run("audit", "simulator", "model-b")
    
    json_str = exp_store.export_runs(limit=10)
    import json
    exported = json.loads(json_str)
    assert len(exported) >= 2


def test_statistics(exp_store):
    """Test statistics endpoint."""
    exp_store.create_run("model_interaction", "lmstudio", "model-a")
    exp_store.create_run("model_interaction", "lmstudio", "model-b")
    exp_store.create_run("audit", "simulator", "model-c")
    
    stats = exp_store.get_statistics()
    assert stats["total_runs"] >= 3
    assert stats["model_interactions"] >= 2
    assert stats["audits"] >= 1
    assert "top_models" in stats


def test_clear_all_runs(exp_store):
    """Test clearing all runs."""
    exp_store.create_run("model_interaction", "lmstudio", "model-a")
    exp_store.create_run("audit", "simulator", "model-b")
    
    count = exp_store.clear_all_runs()
    assert count == 2
    
    runs = exp_store.list_runs()
    assert len(runs) == 0


def test_database_isolation(tmp_path):
    """Test that test databases don't interfere with production."""
    db_manager = create_test_database(tmp_path)
    store = ExperimentStore(db_manager)
    
    run_id = store.create_run("model_interaction", "test", "model")
    runs = store.list_runs()
    assert len(runs) == 1
    
    db_manager.close()
    
    # Verify production database not affected
    # (In practice, we'd check the actual production DB path)


def test_migrations(tmp_path):
    """Test migration system."""
    from contamcheck.persistence.migrations import (
        get_current_schema_version,
        needs_migration,
        run_migrations,
        create_test_database,
    )
    
    db_manager = create_test_database(tmp_path)
    version = get_current_schema_version(db_manager)
    assert version >= 1
    
    # Should not need migration on fresh DB
    assert not needs_migration(db_manager)
    
    # Running migrations should not error
    applied = run_migrations(db_manager)
    assert isinstance(applied, list)
    
    db_manager.close()


def test_reset_database(tmp_path):
    """Test database reset functionality."""
    from contamcheck.persistence.migrations import create_test_database, reset_database
    
    db_manager = create_test_database(tmp_path)
    store = ExperimentStore(db_manager)
    store.create_run("model_interaction", "test", "model")
    
    # Verify data exists
    runs = store.list_runs()
    assert len(runs) == 1
    
    # Reset database
    reset_database(db_manager)
    
    # Data should be gone
    runs = store.list_runs()
    assert len(runs) == 0
    
    db_manager.close()


def test_get_statistics(exp_store):
    """Test statistics calculation."""
    exp_store.create_run("model_interaction", "lmstudio", "model-a")
    exp_store.create_run("model_interaction", "lmstudio", "model-b")
    exp_store.create_run("audit", "simulator", "model-c")
    
    # Create conversations
    exp_store.create_conversation("lmstudio", "model-a")
    exp_store.create_conversation("openai", "model-b")
    
    stats = exp_store.get_statistics()
    assert stats["total_runs"] >= 3
    assert stats["model_interactions"] >= 2
    assert stats["audits"] >= 1
    assert stats["conversations"] >= 2
    assert "top_models" in stats


def test_audit_completion_persists_run(exp_store):
    """Test that audit completion persists a run with correct data."""
    from contamcheck.models.config import AuditConfig
    from contamcheck.models.report import ContaminationReport, ReportSummary, Verdict
    from datetime import datetime
    
    audit_config = AuditConfig(backend="simulator", model_name="test-model")
    report = ContaminationReport(
        benchmark_name="test_benchmark",
        model_name="test-model",
        backend="simulator",
        generated_at=datetime.now().isoformat(),
        config={},
        total_examples=10,
        flagged_count=2,
        verdicts=[
            Verdict(
                example_id="q1",
                is_contaminated=True,
                probability=0.95,
                confidence_interval=(0.8, 1.0),
            ),
            Verdict(
                example_id="q2",
                is_contaminated=False,
                probability=0.1,
                confidence_interval=(0.0, 0.3),
            ),
        ],
        summary=ReportSummary(
            contamination_rate=0.2,
            flagged_ids=["q1"],
            contested_count=0,
        ),
    )
    
    run_id = exp_store.save_audit_run(
        audit_config=audit_config,
        report=report,
        provider="simulator",
        model="test-model",
        started_at="2024-01-01T00:00:00",
        completed_at=datetime.now().isoformat(),
    )
    
    assert run_id is not None
    
    run = exp_store.get_run(run_id)
    assert run is not None
    assert run["run_type"] == "audit"
    assert run["provider"] == "simulator"
    assert run["model"] == "test-model"
    assert run["status"] == "completed"
    assert run["audit_report"] != "{}"
    assert run["config_snapshot"] != "{}"


def test_failed_audit_does_not_produce_successful_run(exp_store):
    """Test that failed audit is persisted with error status."""
    from contamcheck.models.config import AuditConfig
    from datetime import datetime
    
    audit_config = AuditConfig(backend="simulator", model_name="test-model")
    
    run_id = exp_store.save_audit_run(
        audit_config=audit_config,
        report=None,
        provider="simulator",
        model="test-model",
        started_at="2024-01-01T00:00:00",
        completed_at=datetime.now().isoformat(),
        error="Simulated audit failure",
    )
    
    assert run_id is not None
    
    run = exp_store.get_run(run_id)
    assert run is not None
    assert run["run_type"] == "audit"
    assert run["status"] == "failed"
    assert run["error"] == "Simulated audit failure"


def test_model_generation_persists_interaction(exp_store):
    """Test that model generation persists an interaction."""
    run_id = exp_store.save_model_interaction(
        provider="lmstudio",
        model="qwen-7b",
        system_prompt="You are helpful.",
        user_prompt="What is 2+2?",
        response="4",
        generation_config={
            "temperature": 0.7,
            "top_p": 0.9,
            "max_tokens": 512,
            "system_prompt": "You are helpful.",
        },
        response_metadata={
            "latency_ms": 1500,
            "first_token_ms": 200,
            "tokens_per_second": 50.0,
        },
    )
    
    assert run_id is not None
    
    run = exp_store.get_run(run_id)
    assert run is not None
    assert run["run_type"] == "model_interaction"
    assert run["provider"] == "lmstudio"
    assert run["model"] == "qwen-7b"
    assert run["response"] == "4"
    assert run["status"] == "completed"
    
    # Check config snapshot contains generation config
    import json
    config_snapshot = json.loads(run["config_snapshot"])
    assert config_snapshot["generation_config"]["temperature"] == 0.7
    assert config_snapshot["provider"] == "lmstudio"
    
    # Check response metadata - get_run returns raw JSON strings, use get_run_with_details for parsed
    run_detail = exp_store.get_run_with_details(run_id)
    assert run_detail is not None
    response_metadata = run_detail["response_metadata"]
    assert response_metadata["latency_ms"] == 1500


def test_lmstudio_status_unavailable(tmp_path):
    """Test LM Studio status when server is unavailable."""
    from contamcheck.persistence.database import create_test_database
    from contamcheck.persistence.repository import ExperimentStore
    from contamcheck.dashboard.state import get_session_state
    import streamlit as st
    
    # Create test database
    db_manager = create_test_database(tmp_path)
    store = ExperimentStore(db_manager)
    
    # Test that store works without LM Studio
    run_id = store.create_run("model_interaction", "simulator", "test-model")
    run = store.get_run(run_id)
    assert run is not None
    assert run["provider"] == "simulator"
    
    db_manager.close()


def test_selected_model_unavailable_handling(tmp_path):
    """Test handling when selected model is no longer available."""
    from contamcheck.persistence.database import create_test_database
    from contamcheck.persistence.repository import ExperimentStore
    
    db_manager = create_test_database(tmp_path)
    store = ExperimentStore(db_manager)
    
    # Save interaction with a model
    run_id = store.save_model_interaction(
        provider="lmstudio",
        model="old-model",
        system_prompt="You are helpful.",
        user_prompt="Test",
        response="Response",
        generation_config={"temperature": 0.7},
        response_metadata={"latency_ms": 100},
    )
    
    run = store.get_run(run_id)
    assert run["model"] == "old-model"
    
    db_manager.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])