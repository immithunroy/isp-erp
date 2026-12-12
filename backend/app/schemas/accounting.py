from __future__ import annotations

from datetime import date as dt_date
from datetime import datetime

from app.schemas.base import ORMModel, TimestampedOut

ACCOUNT_TYPES = {"asset", "liability", "equity", "income", "expense"}
ACCOUNT_KINDS = {
    "cash",
    "bank",
    "accounts_receivable",
    "accounts_payable",
    "inventory",
    "other",
}
PARTY_TYPES = {"customer", "supplier", "employee", "organization"}


# ── Fiscal Period ──────────────────────────────────────────────────────
class FiscalPeriodOut(TimestampedOut):
    id: int
    organization_id: int
    code: str
    name: str
    start_date: dt_date
    end_date: dt_date
    status: str = "open"
    closed_at: datetime | None = None
    closed_by: int | None = None
    notes: str | None = None


class FiscalPeriodCreate(ORMModel):
    organization_id: int
    code: str
    name: str
    start_date: dt_date
    end_date: dt_date
    notes: str | None = None


class FiscalPeriodUpdate(ORMModel):
    name: str | None = None
    start_date: dt_date | None = None
    end_date: dt_date | None = None
    notes: str | None = None


# ── Chart of Accounts ──────────────────────────────────────────────────
class AccountOut(TimestampedOut):
    id: int
    organization_id: int
    code: str
    name: str
    account_type: str
    account_kind: str = "other"
    parent_id: int | None = None
    is_active: bool = True
    notes: str | None = None


class AccountCreate(ORMModel):
    organization_id: int
    code: str
    name: str
    account_type: str
    account_kind: str = "other"
    parent_id: int | None = None
    is_active: bool = True
    notes: str | None = None


class AccountUpdate(ORMModel):
    code: str | None = None
    name: str | None = None
    account_type: str | None = None
    account_kind: str | None = None
    parent_id: int | None = None
    is_active: bool | None = None
    notes: str | None = None


# ── Journal ────────────────────────────────────────────────────────────
class JournalLineIn(ORMModel):
    account_id: int
    debit: float = 0
    credit: float = 0
    party_type: str | None = None
    party_id: int | None = None
    notes: str | None = None


class JournalLineOut(ORMModel):
    id: int
    journal_entry_id: int
    account_id: int
    account_code: str | None = None
    account_name: str | None = None
    debit: float
    credit: float
    party_type: str | None = None
    party_id: int | None = None
    notes: str | None = None


class JournalEntryOut(TimestampedOut):
    id: int
    organization_id: int
    journal_number: str
    entry_date: dt_date
    narration: str | None = None
    status: str = "draft"
    currency: str = "USD"
    fiscal_period_id: int | None = None
    source_type: str | None = None
    source_id: int | None = None
    reversal_of_id: int | None = None
    reversed_by_id: int | None = None
    created_by: int | None = None
    posted_by: int | None = None
    posted_at: datetime | None = None
    total_debit: float = 0
    total_credit: float = 0
    lines: list[JournalLineOut] = []


class JournalEntryCreate(ORMModel):
    organization_id: int
    journal_number: str
    entry_date: dt_date
    narration: str | None = None
    currency: str = "USD"
    fiscal_period_id: int | None = None
    source_type: str | None = None
    source_id: int | None = None
    lines: list[JournalLineIn] = []


class JournalEntryUpdate(ORMModel):
    # Draft-only edit. Lines, when supplied, replace the whole set.
    entry_date: dt_date | None = None
    narration: str | None = None
    currency: str | None = None
    fiscal_period_id: int | None = None
    lines: list[JournalLineIn] | None = None


class JournalReverse(ORMModel):
    journal_number: str
    entry_date: dt_date
    narration: str | None = None


# ── Reports (plain dicts shaped by the service) ────────────────────────
class LedgerLineOut(ORMModel):
    journal_entry_id: int
    journal_number: str
    entry_date: dt_date
    narration: str | None = None
    debit: float
    credit: float
    balance: float
    party_type: str | None = None
    party_id: int | None = None


class TrialBalanceRowOut(ORMModel):
    account_id: int
    account_code: str
    account_name: str
    account_type: str
    total_debit: float
    total_credit: float
    balance: float


class PartyBalanceOut(ORMModel):
    party_type: str | None = None
    party_id: int | None = None
    account_id: int
    account_code: str
    outstanding: float
