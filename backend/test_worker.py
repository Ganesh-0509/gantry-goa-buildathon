# test_worker.py
from worker import WorkerAgent
from pathlib import Path


def test_extract_emails_from_pdf():
    worker = WorkerAgent()
    # Path relative to project root (one level up from backend/)
    pdf_path = Path(__file__).parent.parent / "demo_data" / "sample_resume.pdf"

    result = worker.execute({
        "task": "extract_emails",
        "file_path": str(pdf_path)
    })

    assert "claim" in result
    assert "raw_output" in result
    assert result["claim"]["email_count"] > 0
    assert isinstance(result["raw_output"]["emails"], list)


def test_worker_empty_output():
    """Review Focus #1: Worker should return valid structure even on failure."""
    worker = WorkerAgent()
    result = worker.execute({
        "task": "extract_emails",
        "file_path": "nonexistent.pdf"  # File doesn't exist
    })

    # Worker should return valid structure even on failure
    assert result["claim"]["email_count"] == 0
    assert result["raw_output"]["emails"] == []
    assert "error" in result["raw_output"]
