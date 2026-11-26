"""Tests for batch replay safety and idempotency."""
from decimal import Decimal
from ledgermatch.engine.matcher import ReconciliationEngine
from ledgermatch.models import BankTransaction, EntryType, JournalEntry


def test_idempotent_replay_returns_cached_result():
    engine = ReconciliationEngine()
    batch_id = "idem_batch_42"

    internal = [
        JournalEntry(
            transaction_id="tx_idem",
            account_id="1010_CASH",
            entry_type=EntryType.DEBIT,
            amount=Decimal("250.00"),
            currency="USD",
            metadata={"reference": "REF_IDEM"},
        )
    ]

    bank = [
        BankTransaction(
            statement_reference="REF_IDEM",
            external_account_id="CHASE",
            amount=Decimal("250.00"),
            currency="USD",
        )
    ]

    # First run
    report_1 = engine.reconcile(internal, bank, batch_id=batch_id)
    assert report_1.matched_count == 1

    # Second run (exact replay)
    report_2 = engine.reconcile(internal, bank, batch_id=batch_id)
    assert report_2.matched_count == 1
    assert report_1.execution_time_ms == report_2.execution_time_ms
