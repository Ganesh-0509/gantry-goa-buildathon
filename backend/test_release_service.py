"""Tests for release service and sandbox ledger."""
import pytest
from models import Invoice, InvoiceVerificationResult
from sandbox_ledger import SandboxLedger
from release_service import ReleaseService


@pytest.fixture
def ledger():
    """Create empty sandbox ledger."""
    return SandboxLedger()


@pytest.fixture
def release_service(ledger):
    """Create release service with sandbox ledger."""
    return ReleaseService(ledger)


@pytest.fixture
def verified_result():
    """Create a VERIFIED invoice verification result."""
    return InvoiceVerificationResult(
        request_id="req_001",
        deterministic_passed=True,
        deterministic_failures=[],
        adversarial_verdict="PASS",
        adversarial_reason="No semantic discrepancies detected",
        repair_triggered=False,
        final_verdict="VERIFIED",
        final_candidate=[
            Invoice(invoice_id="INV-101", amount_paise=1000000),
            Invoice(invoice_id="INV-102", amount_paise=1520000),
            Invoice(invoice_id="INV-103", amount_paise=1520000),
            Invoice(invoice_id="INV-104", amount_paise=960000)
        ]
    )


@pytest.mark.asyncio
async def test_release_verified_to_empty_ledger(release_service, verified_result):
    """Test clean release to empty ledger writes all records."""
    result = await release_service.release(verified_result, "req_001")

    assert result["released"] is True
    assert result["written"] == 4
    assert "receipt" in result
    assert result["receipt"]["status"] == "COMMITTED"

    # Check ledger state
    ledger_state = release_service.get_ledger_state()
    assert ledger_state["count"] == 4


@pytest.mark.asyncio
async def test_release_blocked_by_unverified(release_service):
    """Test UNVERIFIED outputs are not released."""
    unverified_result = InvoiceVerificationResult(
        request_id="req_002",
        deterministic_passed=True,
        deterministic_failures=[],
        adversarial_verdict="SKIP",
        adversarial_reason="API unavailable",
        repair_triggered=False,
        final_verdict="UNVERIFIED",
        final_candidate=[
            Invoice(invoice_id="INV-101", amount_paise=1000000)
        ]
    )

    result = await release_service.release(unverified_result, "req_002")

    assert result["released"] is False
    assert result["written"] == 0
    assert "Verification failed" in result["reason"]

    # Check ledger is still empty
    ledger_state = release_service.get_ledger_state()
    assert ledger_state["count"] == 0


@pytest.mark.asyncio
async def test_release_blocked_by_failed(release_service):
    """Test FAILED outputs are not released."""
    failed_result = InvoiceVerificationResult(
        request_id="req_003",
        deterministic_passed=False,
        deterministic_failures=[{"check": "count_mismatch"}],
        adversarial_verdict="FAIL",
        adversarial_reason="Duplicate IDs detected",
        repair_triggered=True,
        repair_success=False,
        final_verdict="FAILED",
        final_candidate=[
            Invoice(invoice_id="INV-101", amount_paise=1000000)
        ]
    )

    result = await release_service.release(failed_result, "req_003")

    assert result["released"] is False
    assert result["written"] == 0

    # Check ledger is still empty
    ledger_state = release_service.get_ledger_state()
    assert ledger_state["count"] == 0


@pytest.mark.asyncio
async def test_release_blocked_by_conflict(release_service, verified_result):
    """Test release blocked when records already exist."""
    # Pre-populate INV-103 (simulating reviewer manual entry)
    release_service.ledger.entries["INV-103"] = Invoice(
        invoice_id="INV-103",
        amount_paise=1520000
    )

    result = await release_service.release(verified_result, "req_001")

    assert result["released"] is False
    assert result["written"] == 0
    assert "INV-103" in result["conflicts"]
    assert "Pre-existing records detected" in result["reason"]
    assert result["verdict_was"] == "VERIFIED"  # Verification passed!

    # Check ledger still has only 1 entry (the pre-existing one)
    ledger_state = release_service.get_ledger_state()
    assert ledger_state["count"] == 1


@pytest.mark.asyncio
async def test_idempotent_release(release_service, verified_result):
    """Test repeated release with same request_id returns cached receipt."""
    # First release
    result1 = await release_service.release(verified_result, "req_001")
    assert result1["released"] is True
    assert result1["written"] == 4

    # Second release with same request_id
    result2 = await release_service.release(verified_result, "req_001")
    assert result2["released"] is True
    assert result2["written"] == 4  # Still reports 4 written
    assert result2.get("idempotent") is True  # Flagged as idempotent
    assert "cached receipt" in result2.get("message", "").lower()

    # Check ledger still has only 4 entries (not 8!)
    ledger_state = release_service.get_ledger_state()
    assert ledger_state["count"] == 4


@pytest.mark.asyncio
async def test_repaired_verified_can_be_released(release_service):
    """Test REPAIRED_VERIFIED outputs can be released."""
    repaired_result = InvoiceVerificationResult(
        request_id="req_004",
        deterministic_passed=True,
        deterministic_failures=[],
        adversarial_verdict="PASS",
        adversarial_reason="No semantic discrepancies after repair",
        repair_triggered=True,
        repair_success=True,
        final_verdict="REPAIRED_VERIFIED",
        final_candidate=[
            Invoice(invoice_id="INV-101", amount_paise=1000000),
            Invoice(invoice_id="INV-102", amount_paise=1520000)
        ]
    )

    result = await release_service.release(repaired_result, "req_004")

    assert result["released"] is True
    assert result["written"] == 2
    assert result["verdict_was"] == "REPAIRED_VERIFIED"


def test_sandbox_ledger_simulate_import(ledger):
    """Test simulation detects conflicts without writing."""
    # Pre-populate one invoice
    ledger.entries["INV-101"] = Invoice(invoice_id="INV-101", amount_paise=1000000)

    # Simulate import with conflict
    invoices = [
        Invoice(invoice_id="INV-101", amount_paise=1000000),  # Conflict!
        Invoice(invoice_id="INV-102", amount_paise=1520000)   # New
    ]

    simulation = ledger.simulate_import(invoices, "req_sim_001")

    assert simulation["simulated"] is True
    assert "INV-101" in simulation["conflicts"]
    assert simulation["would_write"] == 1  # Only INV-102 is new

    # Check ledger unchanged (simulation doesn't write)
    assert ledger.count() == 1


def test_sandbox_ledger_commit_import_clean(ledger):
    """Test commit writes to empty ledger."""
    invoices = [
        Invoice(invoice_id="INV-101", amount_paise=1000000),
        Invoice(invoice_id="INV-102", amount_paise=1520000)
    ]

    receipt = ledger.commit_import(invoices, "req_commit_001", "sim_req_commit_001")

    assert receipt["status"] == "COMMITTED"
    assert receipt["written"] == 2
    assert ledger.count() == 2


def test_sandbox_ledger_commit_import_conflict(ledger):
    """Test commit rejects when conflicts exist."""
    # Pre-populate
    ledger.entries["INV-101"] = Invoice(invoice_id="INV-101", amount_paise=1000000)

    invoices = [
        Invoice(invoice_id="INV-101", amount_paise=1000000),  # Conflict!
        Invoice(invoice_id="INV-102", amount_paise=1520000)
    ]

    receipt = ledger.commit_import(invoices, "req_commit_002", "sim_req_commit_002")

    assert receipt["status"] == "REJECTED"
    assert receipt["written"] == 0
    assert "Conflicts detected" in receipt["reason"]

    # Ledger still has only 1 entry
    assert ledger.count() == 1


def test_sandbox_ledger_reset(ledger):
    """Test ledger reset clears all data."""
    # Add invoices
    ledger.entries["INV-101"] = Invoice(invoice_id="INV-101", amount_paise=1000000)
    ledger.transaction_log.append({"request_id": "req_001", "receipt": {}})

    # Reset
    ledger.reset()

    assert ledger.count() == 0
    assert len(ledger.transaction_log) == 0


def test_release_service_get_ledger_state(release_service):
    """Test getting ledger state."""
    # Add some invoices
    release_service.ledger.entries["INV-101"] = Invoice(
        invoice_id="INV-101",
        amount_paise=1000000
    )

    state = release_service.get_ledger_state()

    assert state["count"] == 1
    assert len(state["entries"]) == 1
    assert state["entries"][0]["invoice_id"] == "INV-101"


def test_release_service_reset_ledger(release_service):
    """Test resetting ledger via release service."""
    # Add invoice
    release_service.ledger.entries["INV-101"] = Invoice(
        invoice_id="INV-101",
        amount_paise=1000000
    )

    # Reset
    result = release_service.reset_ledger()

    assert result["reset"] is True
    assert release_service.ledger.count() == 0
