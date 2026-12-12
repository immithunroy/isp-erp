"""Accounting service (Phase 10): chart of accounts, fiscal periods,
double-entry journals with an immutable posted ledger, subledger
receivable/payable balances, and financial reports.

Rules enforced here:

* Every posted journal balances: total debit == total credit.
* Posted (and reversed) journals are immutable -- they cannot be edited
  or deleted; corrections go through a reversal journal.
* Nothing posts into a closed fiscal period.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import write_audit
from app.errors import problem
from app.models.accounting import Account, FiscalPeriod, JournalEntry, JournalLine
from app.schemas.accounting import ACCOUNT_KINDS, ACCOUNT_TYPES, PARTY_TYPES

_CENT = Decimal("0.01")
_EPS = Decimal("0.005")

# Account types whose natural balance grows with debits; the rest with credits.
_DEBIT_NATURAL = {"asset", "expense"}


def money(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(_CENT)


def _conflict(detail: str):
    return problem(409, "Conflict", detail)


# ── Fiscal periods ─────────────────────────────────────────────────────
def list_periods(
    db: Session,
    *,
    organization_id: int | None = None,
    status: str | None = None,
    offset: int = 0,
    limit: int = 20,
) -> tuple[list[FiscalPeriod], int]:
    stmt = select(FiscalPeriod)
    count_stmt = select(func.count(FiscalPeriod.id))
    if organization_id is not None:
        stmt = stmt.where(FiscalPeriod.organization_id == organization_id)
        count_stmt = count_stmt.where(FiscalPeriod.organization_id == organization_id)
    if status:
        stmt = stmt.where(FiscalPeriod.status == status)
        count_stmt = count_stmt.where(FiscalPeriod.status == status)
    stmt = stmt.order_by(FiscalPeriod.start_date, FiscalPeriod.id)
    total = db.scalar(count_stmt) or 0
    return list(db.scalars(stmt.offset(offset).limit(limit)).all()), total


def get_period(db: Session, period_id: int) -> FiscalPeriod | None:
    return db.get(FiscalPeriod, period_id)


def _validate_period_dates(start: date, end: date) -> None:
    if end < start:
        raise problem(422, "Validation Error", "Fiscal period end_date is before start_date.")


def _check_period_overlap(
    db: Session,
    *,
    organization_id: int,
    start: date,
    end: date,
    exclude_id: int | None = None,
) -> None:
    stmt = select(FiscalPeriod).where(
        FiscalPeriod.organization_id == organization_id,
        FiscalPeriod.start_date <= end,
        FiscalPeriod.end_date >= start,
    )
    if exclude_id is not None:
        stmt = stmt.where(FiscalPeriod.id != exclude_id)
    if db.scalars(stmt).first():
        raise _conflict("Fiscal period overlaps an existing period for this organization.")


def create_period(db: Session, payload: dict, *, user_id: int | None = None) -> FiscalPeriod:
    _validate_period_dates(payload["start_date"], payload["end_date"])
    if db.scalar(
        select(FiscalPeriod).where(
            FiscalPeriod.organization_id == payload["organization_id"],
            FiscalPeriod.code == payload["code"],
        )
    ):
        raise _conflict("Fiscal period code already exists for this organization.")
    _check_period_overlap(
        db,
        organization_id=payload["organization_id"],
        start=payload["start_date"],
        end=payload["end_date"],
    )
    p = FiscalPeriod(**payload)
    db.add(p)
    db.flush()
    write_audit(
        db,
        user_id=user_id,
        action="fiscal_period.create",
        entity_type="fiscal_period",
        entity_id=str(p.id),
        new_value={k: str(v) for k, v in payload.items()},
    )
    db.commit()
    db.refresh(p)
    return p


def update_period(
    db: Session, p: FiscalPeriod, payload: dict, *, user_id: int | None = None
) -> FiscalPeriod:
    if p.status == "closed":
        raise _conflict("A closed fiscal period cannot be edited.")
    start = payload.get("start_date", p.start_date)
    end = payload.get("end_date", p.end_date)
    _validate_period_dates(start, end)
    _check_period_overlap(
        db, organization_id=p.organization_id, start=start, end=end, exclude_id=p.id
    )
    prev = {k: str(getattr(p, k)) for k in payload if hasattr(p, k)}
    for k, v in payload.items():
        setattr(p, k, v)
    db.flush()
    write_audit(
        db,
        user_id=user_id,
        action="fiscal_period.update",
        entity_type="fiscal_period",
        entity_id=str(p.id),
        previous_value=prev,
        new_value={k: str(v) for k, v in payload.items()},
    )
    db.commit()
    db.refresh(p)
    return p


def close_period(db: Session, p: FiscalPeriod, *, user_id: int | None = None) -> FiscalPeriod:
    if p.status == "closed":
        raise _conflict("Fiscal period is already closed.")
    p.status = "closed"
    p.closed_at = datetime.now(UTC)
    p.closed_by = user_id
    db.flush()
    write_audit(
        db,
        user_id=user_id,
        action="fiscal_period.close",
        entity_type="fiscal_period",
        entity_id=str(p.id),
    )
    db.commit()
    db.refresh(p)
    return p


def delete_period(db: Session, p: FiscalPeriod, *, user_id: int | None = None) -> None:
    if p.status == "closed":
        raise _conflict("A closed fiscal period cannot be deleted.")
    if db.scalar(select(func.count(JournalEntry.id)).where(JournalEntry.fiscal_period_id == p.id)):
        raise _conflict("Fiscal period has journal entries and cannot be deleted.")
    write_audit(
        db,
        user_id=user_id,
        action="fiscal_period.delete",
        entity_type="fiscal_period",
        entity_id=str(p.id),
    )
    db.delete(p)
    db.commit()


def period_for_date(db: Session, organization_id: int, on: date) -> FiscalPeriod | None:
    return db.scalar(
        select(FiscalPeriod).where(
            FiscalPeriod.organization_id == organization_id,
            FiscalPeriod.start_date <= on,
            FiscalPeriod.end_date >= on,
        )
    )


# ── Chart of accounts ──────────────────────────────────────────────────
def list_accounts(
    db: Session,
    *,
    search: str | None = None,
    organization_id: int | None = None,
    account_type: str | None = None,
    account_kind: str | None = None,
    is_active: bool | None = None,
    offset: int = 0,
    limit: int = 20,
) -> tuple[list[Account], int]:
    stmt = select(Account)
    count_stmt = select(func.count(Account.id))
    conds = []
    if search:
        like = f"%{search}%"
        conds.append(Account.name.ilike(like) | Account.code.ilike(like))
    if organization_id is not None:
        conds.append(Account.organization_id == organization_id)
    if account_type:
        conds.append(Account.account_type == account_type)
    if account_kind:
        conds.append(Account.account_kind == account_kind)
    if is_active is not None:
        conds.append(Account.is_active == is_active)
    for c in conds:
        stmt = stmt.where(c)
        count_stmt = count_stmt.where(c)
    stmt = stmt.order_by(Account.code, Account.id)
    total = db.scalar(count_stmt) or 0
    return list(db.scalars(stmt.offset(offset).limit(limit)).all()), total


def get_account(db: Session, account_id: int) -> Account | None:
    return db.get(Account, account_id)


def _validate_account_payload(
    db: Session, payload: dict, *, organization_id: int, exclude_id: int | None = None
) -> None:
    if "account_type" in payload and payload["account_type"] not in ACCOUNT_TYPES:
        raise problem(
            422, "Validation Error", f"account_type must be one of {sorted(ACCOUNT_TYPES)}."
        )
    if "account_kind" in payload and payload["account_kind"] not in ACCOUNT_KINDS:
        raise problem(
            422, "Validation Error", f"account_kind must be one of {sorted(ACCOUNT_KINDS)}."
        )
    if "code" in payload:
        stmt = select(Account).where(
            Account.organization_id == organization_id, Account.code == payload["code"]
        )
        if exclude_id is not None:
            stmt = stmt.where(Account.id != exclude_id)
        if db.scalars(stmt).first():
            raise _conflict("Account code already exists for this organization.")
    if payload.get("parent_id") is not None:
        parent = db.get(Account, payload["parent_id"])
        if not parent or parent.organization_id != organization_id:
            raise problem(
                422, "Validation Error", "parent_id account not found in this organization."
            )


def create_account(db: Session, payload: dict, *, user_id: int | None = None) -> Account:
    _validate_account_payload(db, payload, organization_id=payload["organization_id"])
    a = Account(**payload)
    db.add(a)
    db.flush()
    write_audit(
        db,
        user_id=user_id,
        action="account.create",
        entity_type="account",
        entity_id=str(a.id),
        new_value=payload,
    )
    db.commit()
    db.refresh(a)
    return a


def update_account(
    db: Session, a: Account, payload: dict, *, user_id: int | None = None
) -> Account:
    _validate_account_payload(db, payload, organization_id=a.organization_id, exclude_id=a.id)
    prev = {k: getattr(a, k) for k in payload if hasattr(a, k)}
    for k, v in payload.items():
        setattr(a, k, v)
    db.flush()
    write_audit(
        db,
        user_id=user_id,
        action="account.update",
        entity_type="account",
        entity_id=str(a.id),
        previous_value=prev,
        new_value=payload,
    )
    db.commit()
    db.refresh(a)
    return a


def delete_account(db: Session, a: Account, *, user_id: int | None = None) -> None:
    if db.scalar(select(func.count(JournalLine.id)).where(JournalLine.account_id == a.id)):
        raise _conflict("Account has journal lines and cannot be deleted; deactivate it instead.")
    write_audit(
        db, user_id=user_id, action="account.delete", entity_type="account", entity_id=str(a.id)
    )
    db.delete(a)
    db.commit()


# ── Journals ───────────────────────────────────────────────────────────
def _validate_lines(db: Session, organization_id: int, lines: list[dict]) -> list[dict]:
    if not lines:
        raise problem(422, "Validation Error", "A journal entry needs at least one line.")
    out = []
    for i, ln in enumerate(lines, start=1):
        account = db.get(Account, ln["account_id"])
        if not account or account.organization_id != organization_id:
            raise problem(
                422,
                "Validation Error",
                f"Line {i}: account {ln['account_id']} not found in this organization.",
            )
        if not account.is_active:
            raise problem(422, "Validation Error", f"Line {i}: account {account.code} is inactive.")
        debit = money(ln.get("debit", 0))
        credit = money(ln.get("credit", 0))
        if debit < 0 or credit < 0:
            raise problem(
                422, "Validation Error", f"Line {i}: debit and credit cannot be negative."
            )
        if debit > 0 and credit > 0:
            raise problem(
                422, "Validation Error", f"Line {i}: a line cannot carry both a debit and a credit."
            )
        if debit == 0 and credit == 0:
            raise problem(
                422, "Validation Error", f"Line {i}: a line needs a debit or a credit amount."
            )
        party_type = ln.get("party_type")
        if party_type is not None and party_type not in PARTY_TYPES:
            raise problem(
                422,
                "Validation Error",
                f"Line {i}: party_type must be one of {sorted(PARTY_TYPES)}.",
            )
        clean = dict(ln)
        clean["debit"] = debit
        clean["credit"] = credit
        out.append(clean)
    return out


def list_journals(
    db: Session,
    *,
    search: str | None = None,
    organization_id: int | None = None,
    status: str | None = None,
    source_type: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    offset: int = 0,
    limit: int = 20,
) -> tuple[list[JournalEntry], int]:
    stmt = select(JournalEntry)
    count_stmt = select(func.count(JournalEntry.id))
    conds = []
    if search:
        like = f"%{search}%"
        conds.append(JournalEntry.journal_number.ilike(like) | JournalEntry.narration.ilike(like))
    if organization_id is not None:
        conds.append(JournalEntry.organization_id == organization_id)
    if status:
        conds.append(JournalEntry.status == status)
    if source_type:
        conds.append(JournalEntry.source_type == source_type)
    if date_from:
        conds.append(JournalEntry.entry_date >= date_from)
    if date_to:
        conds.append(JournalEntry.entry_date <= date_to)
    for c in conds:
        stmt = stmt.where(c)
        count_stmt = count_stmt.where(c)
    stmt = stmt.order_by(JournalEntry.entry_date.desc(), JournalEntry.id.desc())
    total = db.scalar(count_stmt) or 0
    return list(db.scalars(stmt.offset(offset).limit(limit)).all()), total


def get_journal(db: Session, journal_id: int) -> JournalEntry | None:
    return db.get(JournalEntry, journal_id)


def _entry_out(db: Session, e: JournalEntry) -> dict:
    accounts = {a.id: a for a in db.scalars(select(Account)).all()}
    data = {
        "id": e.id,
        "organization_id": e.organization_id,
        "journal_number": e.journal_number,
        "entry_date": e.entry_date,
        "narration": e.narration,
        "status": e.status,
        "currency": e.currency,
        "fiscal_period_id": e.fiscal_period_id,
        "source_type": e.source_type,
        "source_id": e.source_id,
        "reversal_of_id": e.reversal_of_id,
        "reversed_by_id": e.reversed_by_id,
        "created_by": e.created_by,
        "posted_by": e.posted_by,
        "posted_at": e.posted_at,
        "created_at": e.created_at,
        "updated_at": e.updated_at,
        "total_debit": float(sum((money(ln.debit) for ln in e.lines), Decimal(0))),
        "total_credit": float(sum((money(ln.credit) for ln in e.lines), Decimal(0))),
        "lines": [
            {
                "id": ln.id,
                "journal_entry_id": ln.journal_entry_id,
                "account_id": ln.account_id,
                "account_code": accounts[ln.account_id].code if ln.account_id in accounts else None,
                "account_name": accounts[ln.account_id].name if ln.account_id in accounts else None,
                "debit": float(money(ln.debit)),
                "credit": float(money(ln.credit)),
                "party_type": ln.party_type,
                "party_id": ln.party_id,
                "notes": ln.notes,
            }
            for ln in e.lines
        ],
    }
    return data


def journal_out(db: Session, journal_id: int) -> dict | None:
    e = db.get(JournalEntry, journal_id)
    return _entry_out(db, e) if e else None


def create_journal(db: Session, payload: dict, *, user_id: int | None = None) -> dict:
    org_id = payload["organization_id"]
    if db.scalar(
        select(JournalEntry).where(
            JournalEntry.organization_id == org_id,
            JournalEntry.journal_number == payload["journal_number"],
        )
    ):
        raise _conflict("Journal number already exists for this organization.")
    if payload.get("fiscal_period_id") is not None:
        period = db.get(FiscalPeriod, payload["fiscal_period_id"])
        if not period or period.organization_id != org_id:
            raise problem(
                422, "Validation Error", "fiscal_period_id not found in this organization."
            )
    lines = _validate_lines(db, org_id, payload.pop("lines", []))
    e = JournalEntry(status="draft", created_by=user_id, **payload)
    db.add(e)
    db.flush()
    for ln in lines:
        db.add(JournalLine(journal_entry_id=e.id, **ln))
    db.flush()
    write_audit(
        db,
        user_id=user_id,
        action="journal.create",
        entity_type="journal_entry",
        entity_id=str(e.id),
        new_value={"journal_number": e.journal_number},
    )
    db.commit()
    db.refresh(e)
    return _entry_out(db, e)


def update_journal(
    db: Session, e: JournalEntry, payload: dict, *, user_id: int | None = None
) -> dict:
    if e.status != "draft":
        raise _conflict("Only a draft journal entry can be edited; posted entries are immutable.")
    lines = payload.pop("lines", None)
    if payload.get("fiscal_period_id") is not None:
        period = db.get(FiscalPeriod, payload["fiscal_period_id"])
        if not period or period.organization_id != e.organization_id:
            raise problem(
                422, "Validation Error", "fiscal_period_id not found in this organization."
            )
    clean_lines = _validate_lines(db, e.organization_id, lines) if lines is not None else None
    for k, v in payload.items():
        setattr(e, k, v)
    if clean_lines is not None:
        for old in list(e.lines):
            db.delete(old)
        db.flush()
        for ln in clean_lines:
            db.add(JournalLine(journal_entry_id=e.id, **ln))
    db.flush()
    write_audit(
        db,
        user_id=user_id,
        action="journal.update",
        entity_type="journal_entry",
        entity_id=str(e.id),
    )
    db.commit()
    db.refresh(e)
    return _entry_out(db, e)


def delete_journal(db: Session, e: JournalEntry, *, user_id: int | None = None) -> None:
    if e.status != "draft":
        raise _conflict(
            "Posted financial transactions can never be deleted; post a reversal instead."
        )
    write_audit(
        db,
        user_id=user_id,
        action="journal.delete",
        entity_type="journal_entry",
        entity_id=str(e.id),
    )
    db.delete(e)
    db.commit()


def _resolve_open_period(db: Session, e: JournalEntry) -> FiscalPeriod | None:
    period = db.get(FiscalPeriod, e.fiscal_period_id) if e.fiscal_period_id else None
    if period is None:
        period = period_for_date(db, e.organization_id, e.entry_date)
    if period is not None and period.status == "closed":
        raise _conflict(f"Fiscal period {period.code} is closed; posting is not allowed.")
    return period


def post_journal(db: Session, e: JournalEntry, *, user_id: int | None = None) -> dict:
    if e.status != "draft":
        raise _conflict(f"Journal entry is {e.status}; only a draft can be posted.")
    if len(e.lines) < 2:
        raise problem(422, "Validation Error", "A journal entry needs at least two lines to post.")
    total_debit = sum((money(ln.debit) for ln in e.lines), Decimal(0))
    total_credit = sum((money(ln.credit) for ln in e.lines), Decimal(0))
    if total_debit <= 0:
        raise problem(422, "Validation Error", "Journal entry total must be greater than zero.")
    if abs(total_debit - total_credit) > _EPS:
        raise problem(
            422,
            "Validation Error",
            f"Journal does not balance: debit {total_debit} != credit {total_credit}.",
        )
    _validate_lines(
        db,
        e.organization_id,
        [
            {
                "account_id": ln.account_id,
                "debit": ln.debit,
                "credit": ln.credit,
                "party_type": ln.party_type,
                "party_id": ln.party_id,
                "notes": ln.notes,
            }
            for ln in e.lines
        ],
    )
    period = _resolve_open_period(db, e)
    if period is not None:
        e.fiscal_period_id = period.id
    e.status = "posted"
    e.posted_at = datetime.now(UTC)
    e.posted_by = user_id
    db.flush()
    write_audit(
        db, user_id=user_id, action="journal.post", entity_type="journal_entry", entity_id=str(e.id)
    )
    db.commit()
    db.refresh(e)
    return _entry_out(db, e)


def reverse_journal(
    db: Session, e: JournalEntry, payload: dict, *, user_id: int | None = None
) -> dict:
    if e.status != "posted":
        raise _conflict("Only a posted journal entry can be reversed.")
    if db.scalar(
        select(JournalEntry).where(
            JournalEntry.organization_id == e.organization_id,
            JournalEntry.journal_number == payload["journal_number"],
        )
    ):
        raise _conflict("Journal number already exists for this organization.")
    reversal = JournalEntry(
        organization_id=e.organization_id,
        journal_number=payload["journal_number"],
        entry_date=payload["entry_date"],
        narration=payload.get("narration") or f"Reversal of {e.journal_number}",
        status="draft",
        currency=e.currency,
        source_type="reverse",
        source_id=e.id,
        reversal_of_id=e.id,
        created_by=user_id,
    )
    db.add(reversal)
    db.flush()
    for ln in e.lines:
        db.add(
            JournalLine(
                journal_entry_id=reversal.id,
                account_id=ln.account_id,
                debit=money(ln.credit),
                credit=money(ln.debit),
                party_type=ln.party_type,
                party_id=ln.party_id,
                notes=ln.notes,
            )
        )
    db.flush()
    period = _resolve_open_period(db, reversal)
    if period is not None:
        reversal.fiscal_period_id = period.id
    reversal.status = "posted"
    reversal.posted_at = datetime.now(UTC)
    reversal.posted_by = user_id
    e.status = "reversed"
    e.reversed_by_id = reversal.id
    db.flush()
    write_audit(
        db,
        user_id=user_id,
        action="journal.reverse",
        entity_type="journal_entry",
        entity_id=str(e.id),
        new_value={"reversal_journal_id": reversal.id},
    )
    db.commit()
    db.refresh(reversal)
    return _entry_out(db, reversal)


# ── Ledger & reports ───────────────────────────────────────────────────
_POSTED = ("posted", "reversed")


def _posted_lines(
    db: Session, organization_id: int, *, date_from: date | None = None, date_to: date | None = None
) -> list[tuple[JournalLine, JournalEntry]]:
    stmt = (
        select(JournalLine, JournalEntry)
        .join(JournalEntry, JournalLine.journal_entry_id == JournalEntry.id)
        .where(JournalEntry.organization_id == organization_id, JournalEntry.status.in_(_POSTED))
    )
    if date_from:
        stmt = stmt.where(JournalEntry.entry_date >= date_from)
    if date_to:
        stmt = stmt.where(JournalEntry.entry_date <= date_to)
    stmt = stmt.order_by(JournalEntry.entry_date, JournalEntry.id, JournalLine.id)
    return [(ln, en) for ln, en in db.execute(stmt).all()]


def ledger(
    db: Session, account: Account, *, date_from: date | None = None, date_to: date | None = None
) -> dict:
    rows = [
        (ln, en)
        for ln, en in _posted_lines(
            db, account.organization_id, date_from=date_from, date_to=date_to
        )
        if ln.account_id == account.id
    ]
    balance = Decimal(0)
    debit_natural = account.account_type in _DEBIT_NATURAL
    lines = []
    for ln, en in rows:
        delta = (
            (money(ln.debit) - money(ln.credit))
            if debit_natural
            else (money(ln.credit) - money(ln.debit))
        )
        balance += delta
        lines.append(
            {
                "journal_entry_id": en.id,
                "journal_number": en.journal_number,
                "entry_date": en.entry_date,
                "narration": en.narration,
                "debit": float(money(ln.debit)),
                "credit": float(money(ln.credit)),
                "balance": float(balance),
                "party_type": ln.party_type,
                "party_id": ln.party_id,
            }
        )
    return {
        "account_id": account.id,
        "account_code": account.code,
        "account_name": account.name,
        "account_type": account.account_type,
        "lines": lines,
        "closing_balance": float(balance),
    }


def trial_balance(db: Session, organization_id: int, *, as_of: date | None = None) -> dict:
    accounts = {
        a.id: a
        for a in db.scalars(select(Account).where(Account.organization_id == organization_id)).all()
    }
    totals: dict[int, Decimal] = {}
    for ln, _en in _posted_lines(db, organization_id, date_to=as_of):
        totals[ln.account_id] = (
            totals.get(ln.account_id, Decimal(0)) + money(ln.debit) - money(ln.credit)
        )
    rows = []
    for acct_id, bal in sorted(totals.items()):
        if bal == 0 or acct_id not in accounts:
            continue
        a = accounts[acct_id]
        rows.append(
            {
                "account_id": acct_id,
                "account_code": a.code,
                "account_name": a.name,
                "account_type": a.account_type,
                "total_debit": float(bal) if bal > 0 else 0.0,
                "total_credit": float(-bal) if bal < 0 else 0.0,
                "balance": float(bal),
            }
        )
    return {
        "organization_id": organization_id,
        "as_of": as_of,
        "rows": rows,
        "total_debit": float(sum(Decimal(str(r["total_debit"])) for r in rows)),
        "total_credit": float(sum(Decimal(str(r["total_credit"])) for r in rows)),
    }


def _type_totals(
    db: Session, organization_id: int, *, date_from=None, date_to=None
) -> dict[str, list[dict]]:
    accounts = {
        a.id: a
        for a in db.scalars(select(Account).where(Account.organization_id == organization_id)).all()
    }
    per: dict[int, Decimal] = {}
    for ln, _en in _posted_lines(db, organization_id, date_from=date_from, date_to=date_to):
        a = accounts.get(ln.account_id)
        if a is None:
            continue
        delta = (
            (money(ln.debit) - money(ln.credit))
            if a.account_type in _DEBIT_NATURAL
            else (money(ln.credit) - money(ln.debit))
        )
        per[ln.account_id] = per.get(ln.account_id, Decimal(0)) + delta
    grouped: dict[str, list[dict]] = {}
    for acct_id, bal in sorted(per.items()):
        a = accounts[acct_id]
        grouped.setdefault(a.account_type, []).append(
            {
                "account_id": acct_id,
                "account_code": a.code,
                "account_name": a.name,
                "account_type": a.account_type,
                "amount": float(bal),
            }
        )
    return grouped


def income_statement(
    db: Session, organization_id: int, *, date_from: date | None = None, date_to: date | None = None
) -> dict:
    grouped = _type_totals(db, organization_id, date_from=date_from, date_to=date_to)
    income_rows = grouped.get("income", [])
    expense_rows = grouped.get("expense", [])
    total_income = sum((Decimal(str(r["amount"])) for r in income_rows), Decimal(0))
    total_expense = sum((Decimal(str(r["amount"])) for r in expense_rows), Decimal(0))
    return {
        "organization_id": organization_id,
        "date_from": date_from,
        "date_to": date_to,
        "income": income_rows,
        "total_income": float(total_income),
        "expenses": expense_rows,
        "total_expenses": float(total_expense),
        "net_income": float(total_income - total_expense),
    }


def balance_sheet(db: Session, organization_id: int, *, as_of: date | None = None) -> dict:
    grouped = _type_totals(db, organization_id, date_to=as_of)
    assets = grouped.get("asset", [])
    liabilities = grouped.get("liability", [])
    equity = grouped.get("equity", [])
    total_assets = sum((Decimal(str(r["amount"])) for r in assets), Decimal(0))
    total_liabilities = sum((Decimal(str(r["amount"])) for r in liabilities), Decimal(0))
    total_equity = sum((Decimal(str(r["amount"])) for r in equity), Decimal(0))
    # Retained earnings = cumulative net income up to as_of.
    stmt = income_statement(db, organization_id, date_to=as_of)
    retained = Decimal(str(stmt["net_income"]))
    return {
        "organization_id": organization_id,
        "as_of": as_of,
        "assets": assets,
        "total_assets": float(total_assets),
        "liabilities": liabilities,
        "total_liabilities": float(total_liabilities),
        "equity": equity,
        "total_equity": float(total_equity),
        "retained_earnings": float(retained),
        "balances": abs(total_assets - (total_liabilities + total_equity + retained)) <= _EPS,
    }


def party_balances(db: Session, organization_id: int, *, account_kind: str) -> list[dict]:
    accounts = {
        a.id: a
        for a in db.scalars(
            select(Account).where(
                Account.organization_id == organization_id, Account.account_kind == account_kind
            )
        ).all()
    }
    if not accounts:
        return []
    is_receivable = account_kind == "accounts_receivable"
    per: dict[tuple, Decimal] = {}
    for ln, _en in _posted_lines(db, organization_id):
        if ln.account_id not in accounts:
            continue
        delta = (
            (money(ln.debit) - money(ln.credit))
            if is_receivable
            else (money(ln.credit) - money(ln.debit))
        )
        key = (ln.party_type, ln.party_id, ln.account_id)
        per[key] = per.get(key, Decimal(0)) + delta
    rows = []
    for (party_type, party_id, acct_id), bal in sorted(
        per.items(), key=lambda kv: (str(kv[0][0]), kv[0][1] or 0, kv[0][2])
    ):
        if bal == 0:
            continue
        rows.append(
            {
                "party_type": party_type,
                "party_id": party_id,
                "account_id": acct_id,
                "account_code": accounts[acct_id].code,
                "outstanding": float(bal),
            }
        )
    return rows
