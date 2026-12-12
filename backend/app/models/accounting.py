from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.core import BigIntType

# ── Fiscal Period ──────────────────────────────────────────────────────


class FiscalPeriod(TimestampMixin, Base):
    __tablename__ = "fiscal_periods"
    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_fiscal_period_org_code"),
    )

    id: Mapped[int] = mapped_column(BigIntType, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    code: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    # open | closed
    status: Mapped[str] = mapped_column(String(20), server_default="open", nullable=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_by: Mapped[int | None] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL")
    )
    notes: Mapped[str | None] = mapped_column(Text)


# ── Chart of Accounts ──────────────────────────────────────────────────


class Account(TimestampMixin, Base):
    __tablename__ = "accounts"
    __table_args__ = (UniqueConstraint("organization_id", "code", name="uq_account_org_code"),)

    id: Mapped[int] = mapped_column(BigIntType, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    code: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    # asset | liability | equity | income | expense
    account_type: Mapped[str] = mapped_column(String(20), nullable=False)
    # cash | bank | accounts_receivable | accounts_payable | inventory | other
    account_kind: Mapped[str] = mapped_column(String(30), server_default="other", nullable=False)
    parent_id: Mapped[int | None] = mapped_column(
        BigIntType, ForeignKey("accounts.id", ondelete="SET NULL")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, server_default="true", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)

    parent = relationship("Account", remote_side=[id])


# ── Journal Entry + Lines ──────────────────────────────────────────────


class JournalEntry(TimestampMixin, Base):
    __tablename__ = "journal_entries"
    __table_args__ = (
        UniqueConstraint("organization_id", "journal_number", name="uq_journal_org_number"),
    )

    id: Mapped[int] = mapped_column(BigIntType, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    journal_number: Mapped[str] = mapped_column(Text, nullable=False)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    narration: Mapped[str | None] = mapped_column(Text)
    # draft | posted | reversed
    status: Mapped[str] = mapped_column(String(20), server_default="draft", nullable=False)
    currency: Mapped[str] = mapped_column(String(3), server_default="USD", nullable=False)
    fiscal_period_id: Mapped[int | None] = mapped_column(
        BigIntType, ForeignKey("fiscal_periods.id", ondelete="SET NULL")
    )
    # Free-form origin, e.g. manual | purchase_order | reverse. source_id is
    # deliberately not a foreign key: several source tables may feed journals.
    source_type: Mapped[str | None] = mapped_column(String(40))
    source_id: Mapped[int | None] = mapped_column(BigIntType)
    reversal_of_id: Mapped[int | None] = mapped_column(
        BigIntType, ForeignKey("journal_entries.id", ondelete="SET NULL")
    )
    reversed_by_id: Mapped[int | None] = mapped_column(
        BigIntType, ForeignKey("journal_entries.id", ondelete="SET NULL")
    )
    created_by: Mapped[int | None] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL")
    )
    posted_by: Mapped[int | None] = mapped_column(
        BigIntType, ForeignKey("users.id", ondelete="SET NULL")
    )
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    lines = relationship("JournalLine", back_populates="entry", cascade="all, delete-orphan")
    fiscal_period = relationship("FiscalPeriod")


class JournalLine(Base):
    __tablename__ = "journal_lines"

    id: Mapped[int] = mapped_column(BigIntType, primary_key=True, autoincrement=True)
    journal_entry_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("journal_entries.id", ondelete="CASCADE"), nullable=False
    )
    account_id: Mapped[int] = mapped_column(
        BigIntType, ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False
    )
    debit: Mapped[float] = mapped_column(Numeric(16, 2), server_default="0", nullable=False)
    credit: Mapped[float] = mapped_column(Numeric(16, 2), server_default="0", nullable=False)
    # Optional subledger party for receivables/payables, e.g.
    # customer | supplier | employee. party_id is not a foreign key for the
    # same reason as source_id on the entry header.
    party_type: Mapped[str | None] = mapped_column(String(30))
    party_id: Mapped[int | None] = mapped_column(BigIntType)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    entry = relationship("JournalEntry", back_populates="lines")
    account = relationship("Account")
