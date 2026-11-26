"""Matching algorithms for 1:1, 1:N batch settlements, and N:M FX tolerance."""
from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional, Tuple
from ledgermatch.models import BankTransaction, JournalEntry, MatchRule, ReconciliationMatch


def match_one_to_one(
    internal_entries: List[JournalEntry],
    bank_txs: List[BankTransaction],
    batch_id: str,
) -> Tuple[List[ReconciliationMatch], List[JournalEntry], List[BankTransaction]]:
    """
    Executes 1:1 exact matching on statement reference, currency, and amount.
    """
    matches: List[ReconciliationMatch] = []
    unmatched_bank: Dict[Tuple[str, str, Decimal], BankTransaction] = {}

    for b in bank_txs:
        key = (b.statement_reference, b.currency, b.amount)
        unmatched_bank[key] = b

    remaining_internal: List[JournalEntry] = []

    for internal in internal_entries:
        ref = internal.metadata.get("reference") or internal.transaction_id
        key = (ref, internal.currency, internal.amount)

        if key in unmatched_bank:
            matched_bank = unmatched_bank.pop(key)
            matches.append(
                ReconciliationMatch(
                    batch_id=batch_id,
                    match_rule=MatchRule.ONE_TO_ONE,
                    internal_transaction_ids=[internal.id],
                    external_transaction_ids=[matched_bank.id],
                    total_internal_amount=internal.amount,
                    total_external_amount=matched_bank.amount,
                    variance=Decimal("0.00"),
                )
            )
        else:
            remaining_internal.append(internal)

    return matches, remaining_internal, list(unmatched_bank.values())


def match_one_to_many(
    internal_entries: List[JournalEntry],
    payout_tx: BankTransaction,
    batch_id: str,
    fee_percentage: Decimal = Decimal("0.02"),  # 2% standard processing fee
) -> Optional[ReconciliationMatch]:
    """
    Matches 1 external bulk payout against N internal customer transactions minus fees.
    """
    total_internal = sum(e.amount for e in internal_entries)
    expected_net_payout = total_internal * (Decimal("1.00") - fee_percentage)

    # Check if payout matches net amount within 1 cent rounding
    if abs(payout_tx.amount - expected_net_payout) <= Decimal("0.01"):
        return ReconciliationMatch(
            batch_id=batch_id,
            match_rule=MatchRule.ONE_TO_MANY,
            internal_transaction_ids=[e.id for e in internal_entries],
            external_transaction_ids=[payout_tx.id],
            total_internal_amount=total_internal,
            total_external_amount=payout_tx.amount,
            variance=round(payout_tx.amount - expected_net_payout, 2),
        )
    return None


def match_fx_tolerance(
    internal: JournalEntry,
    external: BankTransaction,
    expected_fx_rate: Decimal,
    tolerance_bps: int = 50,  # 50 basis points (0.50%)
    batch_id: str = "fx_batch",
) -> Optional[ReconciliationMatch]:
    """
    Matches cross-currency transactions within basis points tolerance.
    """
    expected_external_amt = internal.amount * expected_fx_rate
    diff = abs(external.amount - expected_external_amt)
    max_allowed_diff = expected_external_amt * (Decimal(tolerance_bps) / Decimal(10000))

    if diff <= max_allowed_diff:
        return ReconciliationMatch(
            batch_id=batch_id,
            match_rule=MatchRule.FX_TOLERANCE,
            internal_transaction_ids=[internal.id],
            external_transaction_ids=[external.id],
            total_internal_amount=internal.amount,
            total_external_amount=external.amount,
            variance=round(diff, 4),
        )
    return None
