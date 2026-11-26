"""Out-of-Proof Exception Queue and failure classification."""
from __future__ import annotations

from decimal import Decimal
from typing import List, Optional
from ledgermatch.models import BankTransaction, JournalEntry, ReconciliationException


class ExceptionClassifier:
    """Classifies unmatched transactions into categorized audit exceptions."""

    def __init__(self):
        self._exceptions: List[ReconciliationException] = []

    def record_unmatched_external(self, batch_id: str, bank_tx: BankTransaction) -> ReconciliationException:
        exc = ReconciliationException(
            batch_id=batch_id,
            external_transaction_id=bank_tx.id,
            error_code="UNMATCHED_EXTERNAL",
            variance_amount=bank_tx.amount,
            reason=f"External bank record ref '{bank_tx.statement_reference}' ({bank_tx.amount} {bank_tx.currency}) has no corresponding internal journal entry.",
        )
        self._exceptions.append(exc)
        return exc

    def record_unmatched_internal(self, batch_id: str, internal_entry: JournalEntry) -> ReconciliationException:
        exc = ReconciliationException(
            batch_id=batch_id,
            internal_transaction_id=internal_entry.id,
            error_code="MISSING_BANK_SETTLEMENT",
            variance_amount=internal_entry.amount,
            reason=f"Internal journal entry tx '{internal_entry.transaction_id}' ({internal_entry.amount} {internal_entry.currency}) was never settled by external clearing.",
        )
        self._exceptions.append(exc)
        return exc

    def record_variance_exception(
        self,
        batch_id: str,
        internal_id: str,
        external_id: str,
        variance: Decimal,
        reason: str,
    ) -> ReconciliationException:
        exc = ReconciliationException(
            batch_id=batch_id,
            internal_transaction_id=internal_id,
            external_transaction_id=external_id,
            error_code="OUT_OF_PROOF_VARIANCE",
            variance_amount=variance,
            reason=reason,
        )
        self._exceptions.append(exc)
        return exc

    def all_exceptions(self) -> List[ReconciliationException]:
        return list(self._exceptions)
