"""High-Throughput Financial Reconciliation Engine Orchestrator."""
from __future__ import annotations

import time
import uuid
from decimal import Decimal
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from ledgermatch.engine.exceptions import ExceptionClassifier
from ledgermatch.engine.rules import match_fx_tolerance, match_one_to_many, match_one_to_one
from ledgermatch.idempotency import IdempotencyManager
from ledgermatch.models import BankTransaction, JournalEntry, ReconciliationException, ReconciliationMatch


class ReconciliationReport(BaseModel):
    batch_id: str
    total_internal_records: int
    total_bank_records: int
    matched_count: int
    exception_count: int
    total_matched_volume: Decimal
    total_unmatched_volume: Decimal
    execution_time_ms: float
    matches: List[ReconciliationMatch] = Field(default_factory=list)
    exceptions: List[ReconciliationException] = Field(default_factory=list)


class ReconciliationEngine:
    """Enterprise multi-way reconciliation orchestrator."""

    def __init__(self):
        self.idempotency = IdempotencyManager()
        self.exceptions = ExceptionClassifier()

    def reconcile(
        self,
        internal_entries: List[JournalEntry],
        bank_txs: List[BankTransaction],
        batch_id: Optional[str] = None,
        expected_fx_rates: Optional[Dict[str, Decimal]] = None,
    ) -> ReconciliationReport:
        bid = batch_id or str(uuid.uuid4())
        start_time = time.perf_counter()

        # Step 1: Idempotency Check
        fp = self.idempotency.compute_batch_fingerprint(
            bid, [{"id": b.id, "amt": str(b.amount)} for b in bank_txs]
        )
        if self.idempotency.is_processed(fp):
            cached = self.idempotency.get_cached_result(fp)
            return cached

        all_matches: List[ReconciliationMatch] = []

        # Step 2: 1:1 Matching
        matches_1to1, remaining_internal, remaining_bank = match_one_to_one(
            internal_entries=internal_entries,
            bank_txs=bank_txs,
            batch_id=bid,
        )
        all_matches.extend(matches_1to1)

        # Step 3: Multi-Currency FX Matching for remaining items
        if expected_fx_rates and remaining_internal and remaining_bank:
            unmatched_int = []
            for internal in remaining_internal:
                matched = False
                for b_idx, b in enumerate(list(remaining_bank)):
                    rate = expected_fx_rates.get(f"{internal.currency}->{b.currency}")
                    if rate:
                        fx_match = match_fx_tolerance(internal, b, rate, tolerance_bps=50, batch_id=bid)
                        if fx_match:
                            all_matches.append(fx_match)
                            remaining_bank.pop(b_idx)
                            matched = True
                            break
                if not matched:
                    unmatched_int.append(internal)
            remaining_internal = unmatched_int

        # Step 4: Classify remaining records into Out-of-Proof Exception Queue
        batch_exceptions: List[ReconciliationException] = []

        for b in remaining_bank:
            exc = self.exceptions.record_unmatched_external(bid, b)
            batch_exceptions.append(exc)

        for i in remaining_internal:
            exc = self.exceptions.record_unmatched_internal(bid, i)
            batch_exceptions.append(exc)

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0

        total_matched_vol = sum(m.total_external_amount for m in all_matches)
        total_unmatched_vol = sum(e.variance_amount for e in batch_exceptions)

        report = ReconciliationReport(
            batch_id=bid,
            total_internal_records=len(internal_entries),
            total_bank_records=len(bank_txs),
            matched_count=len(all_matches),
            exception_count=len(batch_exceptions),
            total_matched_volume=round(total_matched_vol, 2),
            total_unmatched_volume=round(total_unmatched_vol, 2),
            execution_time_ms=round(elapsed_ms, 2),
            matches=all_matches,
            exceptions=batch_exceptions,
        )

        # Record idempotent completion
        self.idempotency.record_processed(fp, report)
        return report
