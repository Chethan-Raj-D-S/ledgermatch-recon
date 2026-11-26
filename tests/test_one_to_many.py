"""Tests for 1:N batch settlement matching minus processing fees."""
from decimal import Decimal
from ledgermatch.engine.rules import match_one_to_many
from ledgermatch.models import BankTransaction, EntryType, JournalEntry, MatchRule


def test_one_to_many_batch_settlement_match():
    # 3 customer payments totaling $1,000
    internal_entries = [
        JournalEntry(
            transaction_id="tx_c1",
            account_id="1010_CASH",
            entry_type=EntryType.DEBIT,
            amount=Decimal("500.00"),
            currency="USD",
        ),
        JournalEntry(
            transaction_id="tx_c2",
            account_id="1010_CASH",
            entry_type=EntryType.DEBIT,
            amount=Decimal("300.00"),
            currency="USD",
        ),
        JournalEntry(
            transaction_id="tx_c3",
            account_id="1010_CASH",
            entry_type=EntryType.DEBIT,
            amount=Decimal("200.00"),
            currency="USD",
        ),
    ]

    # External bank deposit: $1,000 minus 2% processing fee ($20.00) = $980.00
    bank_payout = BankTransaction(
        statement_reference="STRIPE_PAYOUT_BATCH_7781",
        external_account_id="SILICON_VALLEY_BANK",
        amount=Decimal("980.00"),
        currency="USD",
    )

    match = match_one_to_many(
        internal_entries=internal_entries,
        payout_tx=bank_payout,
        batch_id="batch_batch_001",
        fee_percentage=Decimal("0.02"),
    )

    assert match is not None
    assert match.match_rule == MatchRule.ONE_TO_MANY
    assert match.total_internal_amount == Decimal("1000.00")
    assert match.total_external_amount == Decimal("980.00")
    assert len(match.internal_transaction_ids) == 3
