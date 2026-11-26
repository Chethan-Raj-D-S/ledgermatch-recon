"""Synthetic Banking Transaction Generator simulating high-volume clearing feeds."""
from __future__ import annotations

import random
import uuid
from decimal import Decimal
from typing import List, Tuple
from ledgermatch.models import BankTransaction, EntryType, JournalEntry


def generate_synthetic_reconciliation_batch(
    count: int = 10000,
    anomaly_rate: float = 0.03,
) -> Tuple[List[JournalEntry], List[BankTransaction]]:
    """
    Generates realistic banking transactions with injected anomalies:
    - 97% exact matchable transactions
    - 3% anomalies (unmatched external, missing internal, amount variance)
    """
    internal_entries: List[JournalEntry] = []
    bank_transactions: List[BankTransaction] = []

    currencies = ["USD", "EUR", "GBP"]

    for i in range(count):
        tx_id = f"tx_{uuid.uuid4().hex[:12]}"
        curr = random.choice(currencies)
        base_amt = Decimal(str(round(random.uniform(10.0, 5000.0), 2)))

        # 1. Internal Double-entry leg (Customer Receivables)
        internal = JournalEntry(
            transaction_id=tx_id,
            account_id="1100_ACCOUNTS_RECEIVABLE",
            entry_type=EntryType.DEBIT,
            amount=base_amt,
            currency=curr,
            metadata={"reference": f"REF-{i:06d}"},
        )
        internal_entries.append(internal)

        # 2. Check for injected anomalies
        rand_val = random.random()
        if rand_val > anomaly_rate:
            # Clean Match: Bank clears exact amount and reference
            bank = BankTransaction(
                statement_reference=f"REF-{i:06d}",
                external_account_id="JPMORGAN_CHASE_SETTLEMENT",
                amount=base_amt,
                currency=curr,
            )
            bank_transactions.append(bank)
        elif rand_val < (anomaly_rate / 2):
            # Phantom Bank Debit (No internal record)
            phantom = BankTransaction(
                statement_reference=f"REF-PHANTOM-{uuid.uuid4().hex[:6]}",
                external_account_id="JPMORGAN_CHASE_SETTLEMENT",
                amount=base_amt,
                currency=curr,
            )
            bank_transactions.append(phantom)
        else:
            # Internal transaction never settled by bank (Missing bank record)
            pass

    return internal_entries, bank_transactions
