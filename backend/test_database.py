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
