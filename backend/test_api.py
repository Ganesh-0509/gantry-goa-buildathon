"""Tests for FastAPI backend."""
import os
import pytest
from fastapi.testclient import TestClient


def test_execute_endpoint():
    """Test POST /execute endpoint."""
    # Import app here to avoid issues if main.py doesn't exist yet
    from main import app

    client = TestClient(app)

    response = client.post("/execute", json={
        "task": "extract_emails",
        "file_path": "demo_data/sample_resume.pdf"
    })

    assert response.status_code == 200
    data = response.json()
    assert "execution_id" in data
    assert "final_verdict" in data


def test_get_executions_endpoint():
    """Test GET /executions endpoint."""
    from main import app

    client = TestClient(app)

    response = client.get("/executions")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


def test_get_execution_by_id_endpoint():
    """Test GET /executions/{id} endpoint."""
    from main import app

    client = TestClient(app)

    # First, create an execution
    create_response = client.post("/execute", json={
        "task": "extract_emails",
        "file_path": "demo_data/sample_resume.pdf"
    })

    assert create_response.status_code == 200
    execution_id = create_response.json()["execution_id"]

    # Now retrieve it
    get_response = client.get(f"/executions/{execution_id}")

    assert get_response.status_code == 200
    data = get_response.json()
    assert data["id"] == execution_id


def test_websocket_connection():
    """Test WebSocket connection."""
    from main import app

    client = TestClient(app)

    with client.websocket_connect("/ws/test-execution-id") as websocket:
        data = websocket.receive_json()
        assert data["status"] == "connected"
        assert data["execution_id"] == "test-execution-id"


def test_execute_endpoint_with_invalid_input():
    """Test POST /execute with invalid input."""
    from main import app

    client = TestClient(app)

    response = client.post("/execute", json={
        "task": "invalid_task",
        "file_path": "nonexistent.pdf"
    })

    # Should still return 200 but with FAILED verdict
    assert response.status_code == 200
    data = response.json()
    assert data["final_verdict"] == "FAILED"
