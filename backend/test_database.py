# test_database.py
import os
import tempfile
from database import Database
from models import ExecutionTrace


def test_create_execution_trace():
    db = Database(":memory:")
    db.create_tables()

    trace_id = db.log_execution(ExecutionTrace(
        task_type="email_extraction",
        task_input={"file_path": "test.pdf"},
        worker_claim={"email_count": 10},
        final_verdict="VERIFIED"
    ))

    assert trace_id is not None
    result = db.get_execution(trace_id)
    assert result["task_type"] == "email_extraction"
    assert result["final_verdict"] == "VERIFIED"


def test_unverified_verdict_storage():
    """Test that UNVERIFIED verdicts are properly stored and retrieved."""
    db = Database(":memory:")
    db.create_tables()

    # Store UNVERIFIED verdict
    trace_id = db.log_execution(ExecutionTrace(
        task_type="api_validation",
        task_input={"endpoint": "/test"},
        worker_claim={"status": "valid"},
        adversarial_verdict="SKIP",
        adversarial_reason="API unavailable",
        final_verdict="UNVERIFIED"
    ))

    assert trace_id is not None
    result = db.get_execution(trace_id)
    assert result["final_verdict"] == "UNVERIFIED"
    assert result["adversarial_verdict"] == "SKIP"
    assert "unavailable" in result["adversarial_reason"].lower()


def test_database_write_failure_graceful():
    """Review Focus #4: Database write failure should not crash."""
    # Create a read-only database file
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.db') as f:
        readonly_db_path = f.name

    try:
        # Create a valid database first
        db = Database(readonly_db_path)
        db.create_tables()
        db.close()

        # Make file read-only on Windows
        import stat
        os.chmod(readonly_db_path, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)

        # Try to write - should return None instead of crashing
        db_readonly = Database(readonly_db_path)
        trace_id = db_readonly.log_execution(ExecutionTrace(
            task_type="test",
            task_input={"key": "value"},
            final_verdict="FAILED"
        ))

        # Should return None, indicating failure but no crash
        assert trace_id is None

    finally:
        # Cleanup: restore write permission and delete
        try:
            os.chmod(readonly_db_path, stat.S_IWUSR | stat.S_IRUSR)
            os.unlink(readonly_db_path)
        except:
            pass  # Cleanup best effort


def test_original_outputs_persistence():
    """P0.5: Test that original outputs are saved and retrieved correctly."""
    db = Database(":memory:")
    db.create_tables()

    # Save trace with original outputs
    trace_id = db.log_execution(ExecutionTrace(
        task_type="test_repair",
        task_input={"task": "test"},
        worker_claim={"version": "repaired", "count": 1},
        raw_tool_output={"result": "repaired_output"},
        original_worker_claim={"version": "original", "count": 10},
        original_raw_tool_output={"result": "original_output"},
        repair_triggered=True,
        repair_success=True,
        final_verdict="REPAIRED_VERIFIED"
    ))

    assert trace_id is not None

    # Retrieve and verify
    result = db.get_execution(trace_id)
    assert result["worker_claim"]["version"] == "repaired"
    assert result["original_worker_claim"]["version"] == "original"
    assert result["raw_tool_output"]["result"] == "repaired_output"
    assert result["original_raw_tool_output"]["result"] == "original_output"


def test_original_outputs_nested_structures():
    """P0.5: Test that nested dictionaries and lists are preserved."""
    db = Database(":memory:")
    db.create_tables()

    original_claim = {
        "invoices": [
            {"id": "INV-101", "amount": 10000},
            {"id": "INV-102", "amount": 15200}
        ],
        "metadata": {"source": "trusted", "count": 2}
    }

    repaired_claim = {
        "invoices": [
            {"id": "INV-101", "amount": 10000},
            {"id": "INV-102", "amount": 15200},
            {"id": "INV-103", "amount": 15200}
        ],
        "metadata": {"source": "trusted", "count": 3}
    }

    trace_id = db.log_execution(ExecutionTrace(
        task_type="invoice_verification",
        task_input={"batch": "test"},
        worker_claim=repaired_claim,
        original_worker_claim=original_claim,
        repair_triggered=True,
        final_verdict="REPAIRED_VERIFIED"
    ))

    assert trace_id is not None

    # Retrieve and verify nested structure
    result = db.get_execution(trace_id)
    assert len(result["original_worker_claim"]["invoices"]) == 2
    assert len(result["worker_claim"]["invoices"]) == 3
    assert result["original_worker_claim"]["metadata"]["count"] == 2
    assert result["worker_claim"]["metadata"]["count"] == 3


def test_empty_dictionary_preservation():
    """P0.5: Test that empty dictionaries are preserved, not lost."""
    db = Database(":memory:")
    db.create_tables()

    trace_id = db.log_execution(ExecutionTrace(
        task_type="test",
        task_input={"key": "value"},
        worker_claim={},  # Empty dict
        raw_tool_output={},  # Empty dict
        original_worker_claim={},  # Empty dict
        original_raw_tool_output={},  # Empty dict
        final_verdict="VERIFIED"
    ))

    assert trace_id is not None

    result = db.get_execution(trace_id)
    # Empty dicts should be preserved
    assert result["worker_claim"] == {}
    assert result["raw_tool_output"] == {}
    assert result["original_worker_claim"] == {}
    assert result["original_raw_tool_output"] == {}


def test_existing_database_migration():
    """P0.5: Test that existing databases are migrated safely."""
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.db') as f:
        db_path = f.name

    try:
        # Create database with realistic OLD schema (pre-P0.5, without original output columns)
        # This simulates a database from before the P0.5 fix
        db_old = Database(db_path)

        # Manually create old schema
        import sqlite3
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Create schema WITHOUT original_worker_claim and original_raw_tool_output
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS execution_traces (
                id TEXT PRIMARY KEY,
                created_at INTEGER NOT NULL,
                task_type TEXT NOT NULL,
                task_input TEXT NOT NULL,
                worker_claim TEXT,
                raw_tool_output TEXT,
                worker_latency_ms INTEGER,
                worker_tokens_used INTEGER,
                worker_cost_usd REAL,
                deterministic_passed INTEGER,
                deterministic_failures TEXT,
                deterministic_latency_ms INTEGER,
                adversarial_verdict TEXT,
                adversarial_reason TEXT,
                adversarial_confidence REAL,
                adversarial_latency_ms INTEGER,
                adversarial_tokens_used INTEGER,
                adversarial_cost_usd REAL,
                repair_triggered INTEGER DEFAULT 0,
                repair_feedback TEXT,
                repair_attempt_count INTEGER DEFAULT 0,
                repair_success INTEGER,
                final_verdict TEXT NOT NULL,
                total_latency_ms INTEGER,
                total_cost_usd REAL
            )
        """)
        conn.commit()
        conn.close()

        # Now open with Database class - should trigger migration
        db = Database(db_path)
        db.create_tables()  # This should add the missing columns

        # Verify we can now save records with original outputs
        new_trace_id = db.log_execution(ExecutionTrace(
            task_type="new_test",
            task_input={"new": "input"},
            worker_claim={"repaired": "data"},
            original_worker_claim={"original": "data"},
            repair_triggered=True,
            final_verdict="REPAIRED_VERIFIED"
        ))

        assert new_trace_id is not None
        new_result = db.get_execution(new_trace_id)
        assert new_result["original_worker_claim"]["original"] == "data"

        db.close()

    finally:
        try:
            os.unlink(db_path)
        except:
            pass


def test_failed_repair_history_preserved():
    """P0.5: Test that failed repair attempts preserve original outputs."""
    db = Database(":memory:")
    db.create_tables()

    trace_id = db.log_execution(ExecutionTrace(
        task_type="test",
        task_input={"task": "test"},
        worker_claim={"final": "attempt", "failed": True},
        original_worker_claim={"initial": "attempt"},
        repair_triggered=True,
        repair_attempt_count=1,
        repair_success=False,
        final_verdict="FAILED"
    ))

    assert trace_id is not None

    result = db.get_execution(trace_id)
    assert result["repair_triggered"] is True
    assert result["repair_success"] is False
    assert result["final_verdict"] == "FAILED"
    # Original must be preserved even when repair failed
    assert result["original_worker_claim"]["initial"] == "attempt"
    assert result["worker_claim"]["failed"] is True


def test_unverified_trace_with_original_outputs():
    """P0.5: Test UNVERIFIED trace preserves original outputs when audit SKIPs after repair."""
    db = Database(":memory:")
    db.create_tables()

    trace_id = db.log_execution(ExecutionTrace(
        task_type="test",
        task_input={"task": "test"},
        worker_claim={"repaired": "output"},
        original_worker_claim={"original": "output"},
        repair_triggered=True,
        repair_attempt_count=1,
        repair_success=False,
        adversarial_verdict="SKIP",
        adversarial_reason="API unavailable after repair",
        final_verdict="UNVERIFIED"
    ))

    assert trace_id is not None

    result = db.get_execution(trace_id)
    assert result["final_verdict"] == "UNVERIFIED"
    assert result["adversarial_verdict"] == "SKIP"
    assert result["repair_triggered"] is True
    # Both original and repaired must be preserved
    assert result["original_worker_claim"]["original"] == "output"
    assert result["worker_claim"]["repaired"] == "output"


def test_application_restart_retrieval():
    """P0.5: Test that traces can be retrieved after application restart (database persistence)."""
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.db') as f:
        db_path = f.name

    try:
        # First "application session" - save trace
        db1 = Database(db_path)
        db1.create_tables()

        trace_id = db1.log_execution(ExecutionTrace(
            task_type="persistent_test",
            task_input={"session": 1},
            worker_claim={"repaired": "data"},
            original_worker_claim={"original": "data"},
            repair_triggered=True,
            final_verdict="REPAIRED_VERIFIED"
        ))

        db1.close()

        # Second "application session" - retrieve trace
        db2 = Database(db_path)
        db2.create_tables()  # Should not lose data

        result = db2.get_execution(trace_id)
        assert result is not None
        assert result["task_type"] == "persistent_test"
        assert result["original_worker_claim"]["original"] == "data"
        assert result["worker_claim"]["repaired"] == "data"

        db2.close()

    finally:
        try:
            os.unlink(db_path)
        except:
            pass
