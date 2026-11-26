-- ==============================================================================
-- LedgerMatch-Recon: Production Financial Double-Entry & Reconciliation Schema
-- Pedigree: Based on Tier-1 Banking Architectures (ABN AMRO, Royal Bank of Canada)
-- Author: Chethan Raj D S (chethanraj.d.s@gmail.com)
-- ==============================================================================

-- 1. Immutable Journal Entries Table (Append-Only)
CREATE TABLE IF NOT EXISTS journal_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transaction_id UUID NOT NULL,
    account_id VARCHAR(64) NOT NULL,
    entry_type VARCHAR(6) NOT NULL CHECK (entry_type IN ('DEBIT', 'CREDIT')),
    amount NUMERIC(18, 4) NOT NULL CHECK (amount > 0),
    currency CHAR(3) NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Index for transaction pairing and audit balance lookups
CREATE INDEX IF NOT EXISTS idx_journal_tx_id ON journal_entries (transaction_id);
CREATE INDEX IF NOT EXISTS idx_journal_account ON journal_entries (account_id, currency, created_at DESC);

-- 2. External Bank / Clearing House Feeds Table
CREATE TABLE IF NOT EXISTS external_bank_transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    statement_reference VARCHAR(128) NOT NULL,
    external_account_id VARCHAR(64) NOT NULL,
    amount NUMERIC(18, 4) NOT NULL,
    currency CHAR(3) NOT NULL,
    cleared_at TIMESTAMPTZ NOT NULL,
    reconciliation_status VARCHAR(20) NOT NULL DEFAULT 'UNMATCHED' 
        CHECK (reconciliation_status IN ('UNMATCHED', 'MATCHED', 'OUT_OF_PROOF', 'SETTLED')),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_bank_ref ON external_bank_transactions (statement_reference);
CREATE INDEX IF NOT EXISTS idx_bank_status ON external_bank_transactions (reconciliation_status, currency);

-- 3. Reconciliation Matches Table (Audit Trail)
CREATE TABLE IF NOT EXISTS reconciliation_matches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_id UUID NOT NULL,
    match_rule VARCHAR(32) NOT NULL CHECK (match_rule IN ('ONE_TO_ONE', 'ONE_TO_MANY', 'FX_TOLERANCE')),
    internal_transaction_ids UUID[] NOT NULL,
    external_transaction_ids UUID[] NOT NULL,
    total_internal_amount NUMERIC(18, 4) NOT NULL,
    total_external_amount NUMERIC(18, 4) NOT NULL,
    variance NUMERIC(18, 4) NOT NULL DEFAULT 0.0,
    matched_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Out-of-Proof Exception Queue
CREATE TABLE IF NOT EXISTS reconciliation_exceptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_id UUID NOT NULL,
    external_tx_id UUID REFERENCES external_bank_transactions(id),
    internal_tx_id UUID,
    error_code VARCHAR(32) NOT NULL,
    variance_amount NUMERIC(18, 4) NOT NULL,
    reason TEXT NOT NULL,
    is_resolved BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_exceptions_resolved ON reconciliation_exceptions (is_resolved, error_code);
