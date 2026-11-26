"""Immutable Double-Entry Ledger enforcing strict mathematical balance invariants."""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from typing import Dict, List, Tuple
from ledgermatch.models import EntryType, JournalEntry


class LedgerInvariantViolation(Exception):
    """Raised when double-entry transactions violate the zero-sum balance rule."""
    pass


class DoubleEntryLedger:
    """In-memory append-only double-entry ledger enforcing zero-sum invariants."""

    def __init__(self):
        self._entries: List[JournalEntry] = []
        self._by_tx: Dict[str, List[JournalEntry]] = defaultdict(list)
        # account_id -> currency -> balance
        self._balances: Dict[Tuple[str, str], Decimal] = defaultdict(lambda: Decimal("0.00"))

    def record_transaction(self, transaction_id: str, entries: List[JournalEntry]) -> None:
        """
        Records a set of journal entries for a single transaction.
        Enforces: sum(debits) - sum(credits) == 0 per currency.
        """
        if len(entries) < 2:
            raise LedgerInvariantViolation(
                f"Transaction {transaction_id} rejected: Double-entry requires at least 2 legs."
            )

        currency_sums: Dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))

        for e in entries:
            if e.amount <= Decimal("0.00"):
                raise LedgerInvariantViolation(
                    f"Entry {e.id} rejected: Amount must be strictly positive, got {e.amount}."
                )

            if e.entry_type == EntryType.DEBIT:
                currency_sums[e.currency] += e.amount
            elif e.entry_type == EntryType.CREDIT:
                currency_sums[e.currency] -= e.amount

        # Check balance for every currency
        for curr, diff in currency_sums.items():
            if diff != Decimal("0.00"):
                raise LedgerInvariantViolation(
                    f"Transaction {transaction_id} is out of balance in {curr} by {diff}."
                )

        # Invariants passed: append to ledger
        for e in entries:
            self._entries.append(e)
            self._by_tx[transaction_id].append(e)
            # Update running account balance
            key = (e.account_id, e.currency)
            if e.entry_type == EntryType.DEBIT:
                self._balances[key] += e.amount
            else:
                self._balances[key] -= e.amount

    def get_account_balance(self, account_id: str, currency: str = "USD") -> Decimal:
        return self._balances.get((account_id, currency), Decimal("0.00"))

    def get_entries_for_tx(self, transaction_id: str) -> List[JournalEntry]:
        return list(self._by_tx.get(transaction_id, []))

    def all_entries(self) -> List[JournalEntry]:
        return list(self._entries)
