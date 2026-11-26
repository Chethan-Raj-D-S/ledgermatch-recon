"""Tests for multi-currency FX matching within basis point tolerance."""
from decimal import Decimal
from ledgermatch.engine.rules import match_fx_tolerance
from ledgermatch.models import BankTransaction, EntryType, JournalEntry, MatchRule


def test_fx_match_within_tolerance():
    # 10,000 EUR transaction at expected 1.0850 USD/EUR = 10,850.00 USD
    internal = JournalEntry(
        transaction_id="tx_eur_01",
        account_id="1020_CASH_EUR",
        entry_type=EntryType.DEBIT,
        amount=Decimal("10000.00"),
        currency="EUR",
    )

    # Bank settles at 10,875.00 USD (within 50 bps = $54.25 max variance)
    bank_tx = BankTransaction(
        statement_reference="SWIFT_FX_EUR_USD",
        external_account_id="BARCLAYS_LONDON",
        amount=Decimal("10875.00"),
        currency="USD",
    )

    match = match_fx_tolerance(
        internal=internal,
        external=bank_tx,
        expected_fx_rate=Decimal("1.0850"),
        tolerance_bps=50,
    )

    assert match is not None
    assert match.match_rule == MatchRule.FX_TOLERANCE
    assert match.variance == Decimal("25.0000")


def test_fx_match_exceeding_tolerance_fails():
    internal = JournalEntry(
        transaction_id="tx_eur_02",
        account_id="1020_CASH_EUR",
        entry_type=EntryType.DEBIT,
        amount=Decimal("10000.00"),
        currency="EUR",
    )

    # Bank settles with large drift ($10,950 instead of $10,850 => $100 drift > $54.25 limit)
    bank_tx = BankTransaction(
        statement_reference="SWIFT_FX_DRIFT",
        external_account_id="BARCLAYS_LONDON",
        amount=Decimal("10950.00"),
        currency="USD",
    )

    match = match_fx_tolerance(
        internal=internal,
        external=bank_tx,
        expected_fx_rate=Decimal("1.0850"),
        tolerance_bps=50,
    )

    assert match is None
