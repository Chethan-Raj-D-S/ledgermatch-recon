"""Live interactive demonstration of LedgerMatch-Recon multi-way matching."""
from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ledgermatch.engine.matcher import ReconciliationEngine
from ledgermatch.ledger import DoubleEntryLedger
from ledgermatch.models import BankTransaction, EntryType, JournalEntry


def main():
    print("=" * 80)
    print("🏦 LedgerMatch-Recon: Live Financial Reconciliation Demonstration")
    print("   Domain Pedigree: Tier-1 Banks (ABN AMRO, Royal Bank of Canada)")
    print("=" * 80)

    # 1. Set up double-entry ledger
    print("\n[STEP 1]: Creating Double-Entry Ledger & Verifying Invariants...")
    ledger = DoubleEntryLedger()

    tx1 = [
        JournalEntry(transaction_id="tx_01", account_id="1010_CASH", entry_type=EntryType.DEBIT, amount=Decimal("1250.00")),
        JournalEntry(transaction_id="tx_01", account_id="4010_REVENUE", entry_type=EntryType.CREDIT, amount=Decimal("1250.00")),
    ]
    ledger.record_transaction("tx_01", tx1)
    print(f"  ├─ Recorded tx_01 (Debit: $1250.00, Credit: $1250.00) -> Invariant: PASSED")
    print(f"  └─ Cash Account Balance: ${ledger.get_account_balance('1010_CASH'):,.2f}")

    # 2. Ingest internal and bank records
    print("\n[STEP 2]: Simulating Ingestion from Core Ledger and Bank Feeds...")
    internal_entries = [
        JournalEntry(transaction_id="tx_01", account_id="1010_CASH", entry_type=EntryType.DEBIT, amount=Decimal("1250.00"), metadata={"reference": "INV-001"}),
        JournalEntry(transaction_id="tx_02", account_id="1010_CASH", entry_type=EntryType.DEBIT, amount=Decimal("3400.50"), metadata={"reference": "INV-002"}),
        JournalEntry(transaction_id="tx_03", account_id="1010_CASH", entry_type=EntryType.DEBIT, amount=Decimal("890.00"), metadata={"reference": "INV-003"}),  # Unmatched
    ]

    bank_feeds = [
        BankTransaction(statement_reference="INV-001", external_account_id="CHASE", amount=Decimal("1250.00")),
        BankTransaction(statement_reference="INV-002", external_account_id="CHASE", amount=Decimal("3400.50")),
        BankTransaction(statement_reference="UNKNOWN-FEE-CHARGE", external_account_id="CHASE", amount=Decimal("45.00")),  # Phantom bank debit
    ]

    print(f"  ├─ Internal Ledger Entries: {len(internal_entries)}")
    print(f"  └─ External Bank Statement Records: {len(bank_feeds)}")

    # 3. Execute Reconciliation Engine
    print("\n[STEP 3]: Running Multi-Way Reconciliation...")
    engine = ReconciliationEngine()
    report = engine.reconcile(internal_entries, bank_feeds, batch_id="demo_batch_live")

    print("\n" + "=" * 80)
    print("📋 RECONCILIATION SUMMARY REPORT")
    print("=" * 80)
    print(f"• Total Matched Volume:    ${report.total_matched_volume:,.2f}")
    print(f"• Matched Pairs Count:     {report.matched_count}")
    print(f"• Out-of-Proof Exceptions: {report.exception_count}")
    print(f"• Execution Latency:       {report.execution_time_ms} ms")

    print("\n[MATCHED SETTLEMENTS]:")
    for m in report.matches:
        print(f"  ✅ Rule: {m.match_rule} | Amount: ${m.total_external_amount:,.2f} | Variance: ${m.variance}")

    print("\n[OUT-OF-PROOF AUDIT QUEUE]:")
    for exc in report.exceptions:
        print(f"  ⚠️  Code: {exc.error_code} | Variance: ${exc.variance_amount:,.2f}")
        print(f"     Reason: {exc.reason}")

    print("\n" + "=" * 80)
    print("✅ LedgerMatch-Recon demonstration finished successfully.")
    print("=" * 80)


if __name__ == "__main__":
    main()
