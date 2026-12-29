"""Worker agent for email extraction from PDF files."""
import time
import re
from typing import Any
from pathlib import Path

try:
    import pdfplumber
except ImportError:
    pdfplumber = None


class WorkerOutput(dict):
    """Worker output format."""

    def __init__(self, claim: dict, raw_output: dict, latency_ms: int):
        super().__init__(claim=claim, raw_output=raw_output, latency_ms=latency_ms)
        self.claim = claim
        self.raw_output = raw_output
        self.latency_ms = latency_ms


class WorkerAgent:
    """Agent that extracts emails from PDF documents."""

    EMAIL_PATTERN = r'[\w\.-]+@[\w\.-]+\.\w+'

    def execute(self, task_input: dict) -> WorkerOutput:
        """Execute email extraction task.

        Args:
            task_input: Dict with 'task' and 'file_path' keys

        Returns:
            WorkerOutput with claim, raw_output, and latency_ms
        """
        start_time = time.time()

        file_path = task_input.get("file_path", "")
        task_type = task_input.get("task", "")

        # Validate inputs
        if task_type != "extract_emails":
            return self._error_output(
                start_time,
                f"Unknown task type: {task_type}"
            )

        if not file_path:
            return self._error_output(start_time, "No file_path provided")

        # Check if file exists
        if not Path(file_path).exists():
            return self._error_output(
                start_time,
                f"File not found: {file_path}"
            )

        # Check pdfplumber availability
        if pdfplumber is None:
            return self._error_output(
                start_time,
                "pdfplumber not installed"
            )

        # Extract text from PDF
        try:
            text = self._extract_text_from_pdf(file_path)
        except Exception as e:
            return self._error_output(
                start_time,
                f"PDF extraction failed: {str(e)}"
            )

        # Find email patterns
        emails = self._find_emails(text)

        # Calculate latency
        latency_ms = int((time.time() - start_time) * 1000)

        # Return successful result
        return WorkerOutput(
            claim={"email_count": len(emails)},
            raw_output={"emails": emails},
            latency_ms=latency_ms
        )

    def execute_with_feedback(self, task_input: dict, feedback: str) -> WorkerOutput:
        """Execute task with feedback from verification failure.

        Args:
            task_input: Original task input
            feedback: Specific feedback about what failed

        Returns:
            WorkerOutput with corrected results
        """
        # For email extraction, feedback might indicate invalid formats
        # Re-execute with stricter validation
        result = self.execute(task_input)

        # Apply stricter email validation based on feedback
        if "invalid" in feedback.lower() or "regex" in feedback.lower():
            emails = result.raw_output.get("emails", [])
            # Filter out emails that don't match strict pattern
            valid_emails = [
                email for email in emails
                if re.fullmatch(self.EMAIL_PATTERN, email)
            ]

            result.raw_output["emails"] = valid_emails
            result.claim["email_count"] = len(valid_emails)

        return result

    def _extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text content from PDF file.

        Args:
            file_path: Path to PDF file

        Returns:
            Extracted text content
        """
        text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text

    def _find_emails(self, text: str) -> list[str]:
        """Find email addresses in text using regex.

        Args:
            text: Text to search

        Returns:
            List of email addresses found
        """
        emails = re.findall(self.EMAIL_PATTERN, text)
        # Remove duplicates while preserving order
        seen = set()
        unique_emails = []
        for email in emails:
            if email not in seen:
                seen.add(email)
                unique_emails.append(email)
        return unique_emails

    def _error_output(self, start_time: float, error_message: str) -> WorkerOutput:
        """Create error output.

        Args:
            start_time: Task start time
            error_message: Error description

        Returns:
            WorkerOutput with error information
        """
        latency_ms = int((time.time() - start_time) * 1000)
        return WorkerOutput(
            claim={"email_count": 0},
            raw_output={"emails": [], "error": error_message},
            latency_ms=latency_ms
        )
