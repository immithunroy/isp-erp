from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.rbac import require_permission
from app.db.session import get_db
from app.errors import problem
from app.models.core import User
from app.pagination import Page, PaginationParams, paginate
from app.schemas.accounting import (
    AccountCreate,
    AccountOut,
    AccountUpdate,
    FiscalPeriodCreate,
    FiscalPeriodOut,
    FiscalPeriodUpdate,
    JournalEntryCreate,
    JournalEntryOut,
    JournalEntryUpdate,
    JournalReverse,
)
from app.services import accounting_service

# ── Fiscal periods ─────────────────────────────────────────────────────
periods_router = APIRouter(prefix="/accounting/fiscal-periods", tags=["accounting-periods"])


@periods_router.get("", response_model=Page[FiscalPeriodOut])
async def list_periods(
    db: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationParams, Depends()],
    organization_id: int | None = Query(None),
    status_filter: str | None = Query(None, alias="status"),
    _: Annotated[User, Depends(require_permission("accounting:periods:read"))] = None,
):
    rows, total = accounting_service.list_periods(
        db,
        organization_id=organization_id,
        status=status_filter,
        offset=pagination.offset,
        limit=pagination.limit,
    )
    return paginate(rows, total, pagination)


@periods_router.get("/{period_id}", response_model=FiscalPeriodOut)
async def get_period(
    period_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("accounting:periods:read"))] = None,
):
    p = accounting_service.get_period(db, period_id)
    if not p:
        raise problem(404, "Not Found", "Fiscal period not found.")
    return p


@periods_router.post("", response_model=FiscalPeriodOut, status_code=status.HTTP_201_CREATED)
async def create_period(
    payload: FiscalPeriodCreate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_permission("accounting:periods:write"))],
):
    return accounting_service.create_period(db, payload.model_dump(), user_id=user.id)


@periods_router.put("/{period_id}", response_model=FiscalPeriodOut)
async def update_period(
    period_id: int,
    payload: FiscalPeriodUpdate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_permission("accounting:periods:write"))],
):
    p = accounting_service.get_period(db, period_id)
    if not p:
        raise problem(404, "Not Found", "Fiscal period not found.")
    return accounting_service.update_period(
        db, p, payload.model_dump(exclude_unset=True), user_id=user.id
    )


@periods_router.post("/{period_id}/close", response_model=FiscalPeriodOut)
async def close_period(
    period_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_permission("accounting:periods:write"))],
):
    p = accounting_service.get_period(db, period_id)
    if not p:
        raise problem(404, "Not Found", "Fiscal period not found.")
    return accounting_service.close_period(db, p, user_id=user.id)


@periods_router.delete("/{period_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_period(
    period_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_permission("accounting:periods:write"))],
):
    p = accounting_service.get_period(db, period_id)
    if not p:
        raise problem(404, "Not Found", "Fiscal period not found.")
    accounting_service.delete_period(db, p, user_id=user.id)
    return None


# ── Chart of accounts ──────────────────────────────────────────────────
accounts_router = APIRouter(prefix="/accounting/accounts", tags=["accounting-accounts"])


@accounts_router.get("", response_model=Page[AccountOut])
async def list_accounts(
    db: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationParams, Depends()],
    search: str | None = Query(None),
    organization_id: int | None = Query(None),
    account_type: str | None = Query(None),
    account_kind: str | None = Query(None),
    is_active: bool | None = Query(None),
    _: Annotated[User, Depends(require_permission("accounting:accounts:read"))] = None,
):
    rows, total = accounting_service.list_accounts(
        db,
        search=search,
        organization_id=organization_id,
        account_type=account_type,
        account_kind=account_kind,
        is_active=is_active,
        offset=pagination.offset,
        limit=pagination.limit,
    )
    return paginate(rows, total, pagination)


@accounts_router.get("/{account_id}", response_model=AccountOut)
async def get_account(
    account_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("accounting:accounts:read"))] = None,
):
    a = accounting_service.get_account(db, account_id)
    if not a:
        raise problem(404, "Not Found", "Account not found.")
    return a


@accounts_router.post("", response_model=AccountOut, status_code=status.HTTP_201_CREATED)
async def create_account(
    payload: AccountCreate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_permission("accounting:accounts:write"))],
):
    return accounting_service.create_account(db, payload.model_dump(), user_id=user.id)


@accounts_router.put("/{account_id}", response_model=AccountOut)
async def update_account(
    account_id: int,
    payload: AccountUpdate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_permission("accounting:accounts:write"))],
):
    a = accounting_service.get_account(db, account_id)
    if not a:
        raise problem(404, "Not Found", "Account not found.")
    return accounting_service.update_account(
        db, a, payload.model_dump(exclude_unset=True), user_id=user.id
    )


@accounts_router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(
    account_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_permission("accounting:accounts:write"))],
):
    a = accounting_service.get_account(db, account_id)
    if not a:
        raise problem(404, "Not Found", "Account not found.")
    accounting_service.delete_account(db, a, user_id=user.id)
    return None


@accounts_router.get("/{account_id}/ledger")
async def get_ledger(
    account_id: int,
    db: Annotated[Session, Depends(get_db)],
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    _: Annotated[User, Depends(require_permission("accounting:reports:read"))] = None,
):
    a = accounting_service.get_account(db, account_id)
    if not a:
        raise problem(404, "Not Found", "Account not found.")
    return accounting_service.ledger(db, a, date_from=date_from, date_to=date_to)


# ── Journals ───────────────────────────────────────────────────────────
journals_router = APIRouter(prefix="/accounting/journals", tags=["accounting-journals"])


@journals_router.get("", response_model=Page[JournalEntryOut])
async def list_journals(
    db: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationParams, Depends()],
    search: str | None = Query(None),
    organization_id: int | None = Query(None),
    status_filter: str | None = Query(None, alias="status"),
    source_type: str | None = Query(None),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    _: Annotated[User, Depends(require_permission("accounting:journals:read"))] = None,
):
    rows, total = accounting_service.list_journals(
        db,
        search=search,
        organization_id=organization_id,
        status=status_filter,
        source_type=source_type,
        date_from=date_from,
        date_to=date_to,
        offset=pagination.offset,
        limit=pagination.limit,
    )
    items = [accounting_service.journal_out(db, r.id) for r in rows]
    return paginate(items, total, pagination)


@journals_router.get("/{journal_id}", response_model=JournalEntryOut)
async def get_journal(
    journal_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("accounting:journals:read"))] = None,
):
    out = accounting_service.journal_out(db, journal_id)
    if not out:
        raise problem(404, "Not Found", "Journal entry not found.")
    return out


@journals_router.post("", response_model=JournalEntryOut, status_code=status.HTTP_201_CREATED)
async def create_journal(
    payload: JournalEntryCreate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_permission("accounting:journals:write"))],
):
    return accounting_service.create_journal(db, payload.model_dump(), user_id=user.id)


@journals_router.put("/{journal_id}", response_model=JournalEntryOut)
async def update_journal(
    journal_id: int,
    payload: JournalEntryUpdate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_permission("accounting:journals:write"))],
):
    e = accounting_service.get_journal(db, journal_id)
    if not e:
        raise problem(404, "Not Found", "Journal entry not found.")
    return accounting_service.update_journal(
        db, e, payload.model_dump(exclude_unset=True), user_id=user.id
    )


@journals_router.delete("/{journal_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_journal(
    journal_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_permission("accounting:journals:write"))],
):
    e = accounting_service.get_journal(db, journal_id)
    if not e:
        raise problem(404, "Not Found", "Journal entry not found.")
    accounting_service.delete_journal(db, e, user_id=user.id)
    return None


@journals_router.post("/{journal_id}/post", response_model=JournalEntryOut)
async def post_journal(
    journal_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_permission("accounting:journals:post"))],
):
    e = accounting_service.get_journal(db, journal_id)
    if not e:
        raise problem(404, "Not Found", "Journal entry not found.")
    return accounting_service.post_journal(db, e, user_id=user.id)


@journals_router.post(
    "/{journal_id}/reverse", response_model=JournalEntryOut, status_code=status.HTTP_201_CREATED
)
async def reverse_journal(
    journal_id: int,
    payload: JournalReverse,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_permission("accounting:journals:post"))],
):
    e = accounting_service.get_journal(db, journal_id)
    if not e:
        raise problem(404, "Not Found", "Journal entry not found.")
    return accounting_service.reverse_journal(db, e, payload.model_dump(), user_id=user.id)


# ── Reports & subledgers ───────────────────────────────────────────────
reports_router = APIRouter(prefix="/accounting/reports", tags=["accounting-reports"])


@reports_router.get("/trial-balance")
async def trial_balance(
    db: Annotated[Session, Depends(get_db)],
    organization_id: int = Query(...),
    as_of: date | None = Query(None),
    _: Annotated[User, Depends(require_permission("accounting:reports:read"))] = None,
):
    return accounting_service.trial_balance(db, organization_id, as_of=as_of)


@reports_router.get("/income-statement")
async def income_statement(
    db: Annotated[Session, Depends(get_db)],
    organization_id: int = Query(...),
    date_from: date | None = Query(None),
    date_to: date | None = Query(None),
    _: Annotated[User, Depends(require_permission("accounting:reports:read"))] = None,
):
    return accounting_service.income_statement(
        db, organization_id, date_from=date_from, date_to=date_to
    )


@reports_router.get("/balance-sheet")
async def balance_sheet(
    db: Annotated[Session, Depends(get_db)],
    organization_id: int = Query(...),
    as_of: date | None = Query(None),
    _: Annotated[User, Depends(require_permission("accounting:reports:read"))] = None,
):
    return accounting_service.balance_sheet(db, organization_id, as_of=as_of)


@reports_router.get("/receivables")
async def receivables(
    db: Annotated[Session, Depends(get_db)],
    organization_id: int = Query(...),
    _: Annotated[User, Depends(require_permission("accounting:reports:read"))] = None,
):
    return accounting_service.party_balances(
        db, organization_id, account_kind="accounts_receivable"
    )


@reports_router.get("/payables")
async def payables(
    db: Annotated[Session, Depends(get_db)],
    organization_id: int = Query(...),
    _: Annotated[User, Depends(require_permission("accounting:reports:read"))] = None,
):
    return accounting_service.party_balances(db, organization_id, account_kind="accounts_payable")
