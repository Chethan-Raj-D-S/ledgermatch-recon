"""Tests for Out-of-Proof exception isolation and classification."""
from decimal import Decimal
from ledgermatch.engine.matcher import ReconciliationEngine
from ledgermatch.models import BankTransaction, EntryType, JournalEntry


def test_unmatched_records_isolated_to_exception_queue():
    engine = ReconciliationEngine()

    internal_entries = [
        JournalEntry(
            transaction_id="tx_internal_only",
            account_id="1010_CASH",
            entry_type=EntryType.DEBIT,
            amount=Decimal("1200.00"),
            currency="USD",
            metadata={"reference": "REF_INTERNAL_ONLY"},
        )
    ]

    bank_txs = [
        BankTransaction(
            statement_reference="REF_PHANTOM_BANK",
            external_account_id="DEUTSCHE_BANK",
            amount=Decimal("999.00"),
            currency="USD",
        )
    ]

    report = engine.reconcile(internal_entries, bank_txs, batch_id="batch_err_01")

    assert report.matched_count == 0
    assert report.exception_count == 2

    error_codes = [e.error_code for e in report.exceptions]
    assert "UNMATCHED_EXTERNAL" in error_codes
    assert "MISSING_BANK_SETTLEMENT" in error_codes
