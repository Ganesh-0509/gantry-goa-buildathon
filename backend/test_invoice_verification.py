"""Tests for invoice verification functionality."""
import pytest
import copy
from verifiers.invoice_verifier import InvoiceVerifier, Invoice


@pytest.fixture
def verifier():
    """Create invoice verifier instance."""
    return InvoiceVerifier()


@pytest.fixture
def valid_trusted_invoices():
    """Valid trusted source invoices (₹50,000 total)."""
    return [
        {"invoice_id": "INV-101", "amount_paise": 1000000, "description": "Office supplies"},
        {"invoice_id": "INV-102", "amount_paise": 1520000, "description": "Software license"},
        {"invoice_id": "INV-103", "amount_paise": 1520000, "description": "Consulting fees"},
        {"invoice_id": "INV-104", "amount_paise": 960000, "description": "Hardware purchase"}
    ]


def test_valid_invoice_batch_passes(verifier, valid_trusted_invoices):
    """Test that valid invoice batch passes all checks."""
    candidate = valid_trusted_invoices.copy()

    result = verifier.verify(candidate, valid_trusted_invoices)

    assert result.passed is True
    assert len(result.failures) == 0
    assert result.latency_ms > 0


def test_duplicate_id_detected(verifier, valid_trusted_invoices):
    """Test duplicate INV-102 is detected (missing INV-103)."""
    candidate = [
        {"invoice_id": "INV-101", "amount_paise": 1000000},
        {"invoice_id": "INV-102", "amount_paise": 1520000},
        {"invoice_id": "INV-102", "amount_paise": 1520000},  # Duplicate!
        {"invoice_id": "INV-104", "amount_paise": 960000}
    ]

    result = verifier.verify(candidate, valid_trusted_invoices)

    assert result.passed is False

    # Check for duplicate_ids failure
    duplicate_failure = next(
        (f for f in result.failures if f["check"] == "duplicate_ids"),
        None
    )
    assert duplicate_failure is not None
    assert "INV-102" in duplicate_failure["ids"]

    # Check for missing_ids failure
    missing_failure = next(
        (f for f in result.failures if f["check"] == "missing_ids"),
        None
    )
    assert missing_failure is not None
    assert "INV-103" in missing_failure["ids"]


def test_missing_id_detected(verifier, valid_trusted_invoices):
    """Test missing invoice ID is detected."""
    candidate = [
        {"invoice_id": "INV-101", "amount_paise": 1000000},
        {"invoice_id": "INV-102", "amount_paise": 1520000},
        # INV-103 missing!
        {"invoice_id": "INV-104", "amount_paise": 960000}
    ]

    result = verifier.verify(candidate, valid_trusted_invoices)

    assert result.passed is False

    missing_failure = next(
        (f for f in result.failures if f["check"] == "missing_ids"),
        None
    )
    assert missing_failure is not None
    assert "INV-103" in missing_failure["ids"]


def test_unexpected_id_detected(verifier, valid_trusted_invoices):
    """Test unexpected invoice ID is detected."""
    candidate = valid_trusted_invoices.copy()
    candidate.append({"invoice_id": "INV-999", "amount_paise": 500000})

    result = verifier.verify(candidate, valid_trusted_invoices)

    assert result.passed is False

    unexpected_failure = next(
        (f for f in result.failures if f["check"] == "unexpected_ids"),
        None
    )
    assert unexpected_failure is not None
    assert "INV-999" in unexpected_failure["ids"]


def test_count_mismatch_detected(verifier, valid_trusted_invoices):
    """Test record count mismatch is detected."""
    candidate = [
        {"invoice_id": "INV-101", "amount_paise": 1000000},
        {"invoice_id": "INV-102", "amount_paise": 1520000}
        # Only 2 instead of 4
    ]

    result = verifier.verify(candidate, valid_trusted_invoices)

    assert result.passed is False

    count_failure = next(
        (f for f in result.failures if f["check"] == "count_mismatch"),
        None
    )
    assert count_failure is not None
    assert count_failure["expected"] == 4
    assert count_failure["actual"] == 2


def test_total_amount_mismatch_detected(verifier, valid_trusted_invoices):
    """Test total amount mismatch is detected."""
    candidate = copy.deepcopy(valid_trusted_invoices)
    # Change one amount
    candidate[0]["amount_paise"] = 999999  # Changed from 1000000

    result = verifier.verify(candidate, valid_trusted_invoices)

    assert result.passed is False

    amount_failure = next(
        (f for f in result.failures if f["check"] == "amount_mismatch"),
        None
    )
    assert amount_failure is not None
    assert amount_failure["expected"] == 5000000  # ₹50,000 in paise
    assert amount_failure["actual"] == 4999999


def test_per_id_amount_mismatch_detected(verifier, valid_trusted_invoices):
    """Test per-ID amount mismatch is detected."""
    candidate = copy.deepcopy(valid_trusted_invoices)
    # Change INV-102 amount (keep total same by adjusting another)
    candidate[1]["amount_paise"] = 1530000  # +10,000 paise
    candidate[0]["amount_paise"] = 990000   # -10,000 paise

    result = verifier.verify(candidate, valid_trusted_invoices)

    assert result.passed is False

    # Should detect amount mismatch for both INV-101 and INV-102
    amount_failures = [
        f for f in result.failures if f["check"] == "amount_mismatch_per_id"
    ]
    assert len(amount_failures) == 2

    ids_with_mismatches = [f["id"] for f in amount_failures]
    assert "INV-101" in ids_with_mismatches
    assert "INV-102" in ids_with_mismatches


def test_multiple_failures_reported(verifier, valid_trusted_invoices):
    """Test that multiple failures are all reported."""
    candidate = [
        {"invoice_id": "INV-101", "amount_paise": 1000000},
        {"invoice_id": "INV-102", "amount_paise": 1520000},
        {"invoice_id": "INV-102", "amount_paise": 1520000},  # Duplicate
        # Missing INV-103 and INV-104, count mismatch
    ]

    result = verifier.verify(candidate, valid_trusted_invoices)

    assert result.passed is False
    assert len(result.failures) >= 3  # At least: duplicate, missing, count

    failure_types = [f["check"] for f in result.failures]
    assert "duplicate_ids" in failure_types
    assert "missing_ids" in failure_types
    assert "count_mismatch" in failure_types


def test_empty_candidate_list(verifier, valid_trusted_invoices):
    """Test empty candidate list is handled."""
    candidate = []

    result = verifier.verify(candidate, valid_trusted_invoices)

    assert result.passed is False

    count_failure = next(
        (f for f in result.failures if f["check"] == "count_mismatch"),
        None
    )
    assert count_failure is not None
    assert count_failure["actual"] == 0


def test_empty_trusted_list(verifier):
    """Test empty trusted list is handled."""
    candidate = [{"invoice_id": "INV-101", "amount_paise": 1000000}]
    trusted = []

    result = verifier.verify(candidate, trusted)

    assert result.passed is False

    unexpected_failure = next(
        (f for f in result.failures if f["check"] == "unexpected_ids"),
        None
    )
    assert unexpected_failure is not None


def test_invoice_model_validation():
    """Test Invoice model validates correctly."""
    # Valid invoice
    inv = Invoice(invoice_id="INV-001", amount_paise=1000000)
    assert inv.invoice_id == "INV-001"
    assert inv.amount_paise == 1000000
    assert inv.description == ""
    assert inv.vendor == ""

    # With optional fields
    inv2 = Invoice(
        invoice_id="INV-002",
        amount_paise=2000000,
        description="Test",
        vendor="Acme Corp"
    )
    assert inv2.description == "Test"
    assert inv2.vendor == "Acme Corp"


def test_latency_is_positive(verifier, valid_trusted_invoices):
    """Test that latency is always positive."""
    candidate = valid_trusted_invoices.copy()

    result = verifier.verify(candidate, valid_trusted_invoices)

    assert result.latency_ms >= 1  # At least 1ms


def test_real_50k_scenario(verifier):
    """Test the actual ₹50,000 scenario from documentation."""
    trusted = [
        {"invoice_id": "INV-101", "amount_paise": 1000000},  # ₹10,000
        {"invoice_id": "INV-102", "amount_paise": 1520000},  # ₹15,200
        {"invoice_id": "INV-103", "amount_paise": 1520000},  # ₹15,200
        {"invoice_id": "INV-104", "amount_paise": 960000}    # ₹9,600
    ]

    # Scenario 1: Duplicate INV-102, missing INV-103
    bad_candidate = [
        {"invoice_id": "INV-101", "amount_paise": 1000000},
        {"invoice_id": "INV-102", "amount_paise": 1520000},
        {"invoice_id": "INV-102", "amount_paise": 1520000},  # Duplicate!
        {"invoice_id": "INV-104", "amount_paise": 960000}
    ]

    result = verifier.verify(bad_candidate, trusted)
    assert result.passed is False

    # Check specific failures
    failure_checks = [f["check"] for f in result.failures]
    assert "duplicate_ids" in failure_checks
    assert "missing_ids" in failure_checks

    # Note: count and total amount still match! (This is the bug we catch)
    # Count: 4 = 4 ✓
    # Total: ₹50,000 = ₹50,000 ✓
    # But records are wrong!
