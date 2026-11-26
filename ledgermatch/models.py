"""Pydantic data models for double-entry journals, bank transactions, and audit records."""
from __future__ import annotations

import uuid
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class EntryType(str, Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"


class MatchStatus(str, Enum):
    UNMATCHED = "UNMATCHED"
    MATCHED = "MATCHED"
    OUT_OF_PROOF = "OUT_OF_PROOF"
    SETTLED = "SETTLED"


class MatchRule(str, Enum):
    ONE_TO_ONE = "ONE_TO_ONE"
    ONE_TO_MANY = "ONE_TO_MANY"
    FX_TOLERANCE = "FX_TOLERANCE"


class JournalEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    transaction_id: str
    account_id: str
    entry_type: EntryType
    amount: Decimal
    currency: str = "USD"
    metadata: Dict[str, Any] = Field(default_factory=dict)


class BankTransaction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    statement_reference: str
    external_account_id: str
    amount: Decimal
    currency: str = "USD"
    status: MatchStatus = MatchStatus.UNMATCHED
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ReconciliationMatch(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    batch_id: str
    match_rule: MatchRule
    internal_transaction_ids: List[str]
    external_transaction_ids: List[str]
    total_internal_amount: Decimal
    total_external_amount: Decimal
    variance: Decimal = Decimal("0.00")


class ReconciliationException(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    batch_id: str
    external_transaction_id: Optional[str] = None
    internal_transaction_id: Optional[str] = None
    error_code: str  # OUT_OF_PROOF_VARIANCE, UNMATCHED_EXTERNAL, etc.
    variance_amount: Decimal
    reason: str
    is_resolved: bool = False
