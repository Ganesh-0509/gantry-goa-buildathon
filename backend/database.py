"""SQLite database operations for AgentGuard execution traces."""
import sqlite3
import json
import uuid
from datetime import datetime
from typing import Optional
from models import ExecutionTrace


class Database:
    """SQLite database for storing execution traces."""

    def __init__(self, db_path: str = "agentguard.db"):
        """Initialize database connection.

        Args:
            db_path: Path to SQLite database file or ":memory:" for in-memory DB
        """
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # Return dict-like rows

    def create_tables(self):
        """Create execution_traces table if it doesn't exist."""
        schema = """
        CREATE TABLE IF NOT EXISTS execution_traces (
            id TEXT PRIMARY KEY,
            created_at INTEGER NOT NULL,

            -- Task metadata
            task_type TEXT NOT NULL,
            task_input TEXT NOT NULL,

            -- Worker execution
            worker_claim TEXT,
            raw_tool_output TEXT,
            worker_latency_ms INTEGER,
            worker_tokens_used INTEGER,
            worker_cost_usd REAL,

            -- Layer 1: Deterministic
            deterministic_passed INTEGER,
            deterministic_failures TEXT,
            deterministic_latency_ms INTEGER,

            -- Layer 2: Adversarial
            adversarial_verdict TEXT,
            adversarial_reason TEXT,
            adversarial_confidence REAL,
            adversarial_latency_ms INTEGER,
            adversarial_tokens_used INTEGER,
            adversarial_cost_usd REAL,

            -- Self-repair
            repair_triggered INTEGER DEFAULT 0,
            repair_feedback TEXT,
            repair_attempt_count INTEGER DEFAULT 0,
            repair_success INTEGER,
            original_worker_claim TEXT,
            original_raw_tool_output TEXT,

            -- Final verdict
            final_verdict TEXT NOT NULL,
            total_latency_ms INTEGER,
            total_cost_usd REAL
        );

        CREATE INDEX IF NOT EXISTS idx_created_at ON execution_traces(created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_task_type ON execution_traces(task_type);
        CREATE INDEX IF NOT EXISTS idx_final_verdict ON execution_traces(final_verdict);
        """

        try:
            cursor = self.conn.cursor()
            cursor.executescript(schema)
            self.conn.commit()

            # Migrate existing databases: add new columns if they don't exist
            self._migrate_original_outputs()
        except sqlite3.Error as e:
            print(f"Database schema creation error: {e}")
            raise

    def _migrate_original_outputs(self):
        """Add original output columns to existing databases."""
        try:
            cursor = self.conn.cursor()

            # Check if columns exist
            cursor.execute("PRAGMA table_info(execution_traces)")
            columns = {row[1] for row in cursor.fetchall()}

            # Add original_worker_claim if missing
            if "original_worker_claim" not in columns:
                cursor.execute("""
                    ALTER TABLE execution_traces
                    ADD COLUMN original_worker_claim TEXT
                """)
                print("Migration: Added original_worker_claim column")

            # Add original_raw_tool_output if missing
            if "original_raw_tool_output" not in columns:
                cursor.execute("""
                    ALTER TABLE execution_traces
                    ADD COLUMN original_raw_tool_output TEXT
                """)
                print("Migration: Added original_raw_tool_output column")

            self.conn.commit()
        except sqlite3.Error as e:
            print(f"Migration warning: {e}")
            # Non-fatal - table might not exist yet

    def log_execution(self, trace: ExecutionTrace) -> Optional[str]:
        """Log an execution trace to the database.

        Args:
            trace: ExecutionTrace object to store

        Returns:
            Trace ID if successful, None if failed
        """
        trace_id = str(uuid.uuid4())
        created_at = int(datetime.utcnow().timestamp())

        # Convert Pydantic model to dict and handle JSON serialization
        trace_dict = trace.model_dump()

        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO execution_traces (
                    id, created_at, task_type, task_input,
                    worker_claim, raw_tool_output, worker_latency_ms,
                    worker_tokens_used, worker_cost_usd,
                    deterministic_passed, deterministic_failures, deterministic_latency_ms,
                    adversarial_verdict, adversarial_reason, adversarial_confidence,
                    adversarial_latency_ms, adversarial_tokens_used, adversarial_cost_usd,
                    repair_triggered, repair_feedback, repair_attempt_count, repair_success,
                    original_worker_claim, original_raw_tool_output,
                    final_verdict, total_latency_ms, total_cost_usd
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                trace_id,
                created_at,
                trace_dict["task_type"],
                json.dumps(trace_dict["task_input"]),
                json.dumps(trace_dict.get("worker_claim")) if trace_dict.get("worker_claim") is not None else None,
                json.dumps(trace_dict.get("raw_tool_output")) if trace_dict.get("raw_tool_output") is not None else None,
                trace_dict.get("worker_latency_ms"),
                trace_dict.get("worker_tokens_used"),
                trace_dict.get("worker_cost_usd"),
                trace_dict.get("deterministic_passed"),
                json.dumps(trace_dict.get("deterministic_failures")) if trace_dict.get("deterministic_failures") else None,
                trace_dict.get("deterministic_latency_ms"),
                trace_dict.get("adversarial_verdict"),
                trace_dict.get("adversarial_reason"),
                trace_dict.get("adversarial_confidence"),
                trace_dict.get("adversarial_latency_ms"),
                trace_dict.get("adversarial_tokens_used"),
                trace_dict.get("adversarial_cost_usd"),
                1 if trace_dict.get("repair_triggered") else 0,
                trace_dict.get("repair_feedback"),
                trace_dict.get("repair_attempt_count", 0),
                1 if trace_dict.get("repair_success") else 0 if trace_dict.get("repair_success") is not None else None,
                json.dumps(trace_dict.get("original_worker_claim")) if trace_dict.get("original_worker_claim") is not None else None,
                json.dumps(trace_dict.get("original_raw_tool_output")) if trace_dict.get("original_raw_tool_output") is not None else None,
                trace_dict["final_verdict"],
                trace_dict.get("total_latency_ms"),
                trace_dict.get("total_cost_usd")
            ))
            self.conn.commit()
            return trace_id
        except sqlite3.Error as e:
            print(f"Warning: Database write failed: {e}")
            return None

    def get_execution(self, trace_id: str) -> Optional[dict]:
        """Retrieve an execution trace by ID.

        Args:
            trace_id: UUID of the trace to retrieve

        Returns:
            Dict with trace data or None if not found
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM execution_traces WHERE id = ?", (trace_id,))
            row = cursor.fetchone()

            if row is None:
                return None

            # Convert Row to dict and deserialize JSON fields
            result = dict(row)

            # Deserialize JSON fields
            json_fields = [
                "task_input", "worker_claim", "raw_tool_output",
                "deterministic_failures",
                "original_worker_claim", "original_raw_tool_output"
            ]
            for field in json_fields:
                if result.get(field):
                    result[field] = json.loads(result[field])

            # Convert boolean fields (stored as INTEGER)
            bool_fields = ["deterministic_passed", "repair_triggered", "repair_success"]
            for field in bool_fields:
                if result.get(field) is not None:
                    result[field] = bool(result[field])

            return result
        except sqlite3.Error as e:
            print(f"Database read error: {e}")
            return None

    def get_recent_executions(self, limit: int = 50) -> list[dict]:
        """Get recent execution traces.

        Args:
            limit: Maximum number of traces to return

        Returns:
            List of execution trace dicts
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT id, created_at, task_type, final_verdict,
                       total_latency_ms, total_cost_usd, repair_triggered
                FROM execution_traces
                ORDER BY created_at DESC
                LIMIT ?
            """, (limit,))

            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"Database query error: {e}")
            return []

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
