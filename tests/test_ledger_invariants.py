"""Tests for Double-Entry Ledger balance invariants and append-only constraints."""
import pytest
from decimal import Decimal
from ledgermatch.ledger import DoubleEntryLedger, LedgerInvariantViolation
from ledgermatch.models import EntryType, JournalEntry


def test_balanced_transaction_records_successfully():
    ledger = DoubleEntryLedger()
    tx_id = "tx_001"

    entries = [
        JournalEntry(
            transaction_id=tx_id,
            account_id="1010_CASH",
            entry_type=EntryType.DEBIT,
            amount=Decimal("1500.00"),
            currency="USD",
        ),
        JournalEntry(
            transaction_id=tx_id,
            account_id="4010_SALES_REVENUE",
            entry_type=EntryType.CREDIT,
            amount=Decimal("1500.00"),
            currency="USD",
        ),
    ]

    ledger.record_transaction(tx_id, entries)

    assert ledger.get_account_balance("1010_CASH", "USD") == Decimal("1500.00")
    assert ledger.get_account_balance("4010_SALES_REVENUE", "USD") == Decimal("-1500.00")
    assert len(ledger.all_entries()) == 2


def test_unbalanced_transaction_raises_invariant_violation():
    ledger = DoubleEntryLedger()
    tx_id = "tx_unbalanced"

    entries = [
        JournalEntry(
            transaction_id=tx_id,
            account_id="1010_CASH",
            entry_type=EntryType.DEBIT,
            amount=Decimal("1500.00"),
            currency="USD",
        ),
        JournalEntry(
            transaction_id=tx_id,
            account_id="4010_SALES_REVENUE",
            entry_type=EntryType.CREDIT,
            amount=Decimal("1490.00"),  # $10 discrepancy!
            currency="USD",
        ),
    ]

    with pytest.raises(LedgerInvariantViolation) as exc_info:
        ledger.record_transaction(tx_id, entries)

    assert "out of balance in USD by 10.00" in str(exc_info.value)
    assert len(ledger.all_entries()) == 0


def test_negative_or_zero_amount_rejected():
    ledger = DoubleEntryLedger()
    tx_id = "tx_invalid_amount"

    entries = [
        JournalEntry(
            transaction_id=tx_id,
            account_id="1010_CASH",
            entry_type=EntryType.DEBIT,
            amount=Decimal("-50.00"),
            currency="USD",
        ),
        JournalEntry(
            transaction_id=tx_id,
            account_id="4010_SALES_REVENUE",
            entry_type=EntryType.CREDIT,
            amount=Decimal("-50.00"),
            currency="USD",
        ),
    ]

    with pytest.raises(LedgerInvariantViolation):
        ledger.record_transaction(tx_id, entries)
