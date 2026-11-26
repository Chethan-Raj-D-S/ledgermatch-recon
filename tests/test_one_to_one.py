"""Tests for 1:1 exact matching on statement reference and amount."""
from decimal import Decimal
from ledgermatch.engine.rules import match_one_to_one
from ledgermatch.models import BankTransaction, EntryType, JournalEntry, MatchRule


def test_one_to_one_exact_match():
    internal_entries = [
        JournalEntry(
            transaction_id="tx_101",
            account_id="1010_CASH",
            entry_type=EntryType.DEBIT,
            amount=Decimal("450.25"),
            currency="USD",
            metadata={"reference": "REF_101"},
        ),
        JournalEntry(
            transaction_id="tx_102",
            account_id="1010_CASH",
            entry_type=EntryType.DEBIT,
            amount=Decimal("890.00"),
            currency="USD",
            metadata={"reference": "REF_102"},
        ),
    ]

    bank_txs = [
        BankTransaction(
            statement_reference="REF_101",
            external_account_id="JPMC",
            amount=Decimal("450.25"),
            currency="USD",
        ),
        BankTransaction(
            statement_reference="REF_999",  # Unmatched
            external_account_id="JPMC",
            amount=Decimal("120.00"),
            currency="USD",
        ),
    ]

    matches, rem_internal, rem_bank = match_one_to_one(
        internal_entries, bank_txs, batch_id="batch_01"
    )

    assert len(matches) == 1
    assert matches[0].match_rule == MatchRule.ONE_TO_ONE
    assert matches[0].total_external_amount == Decimal("450.25")
    assert matches[0].variance == Decimal("0.00")

    assert len(rem_internal) == 1
    assert rem_internal[0].transaction_id == "tx_102"

    assert len(rem_bank) == 1
    assert rem_bank[0].statement_reference == "REF_999"
