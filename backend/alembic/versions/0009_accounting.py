"""phase 10 accounting tables

Revision ID: 0009_accounting
Revises: 0008_procurement
Create Date: 2026-12-12 00:00:00
"""

from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0009_accounting"
down_revision = "0008_procurement"
branch_labels = None
depends_on = None


def _ts_columns():
    return [
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    ]


def upgrade() -> None:
    # ── fiscal_periods ──────────────────────────────────────────────────
    op.create_table(
        "fiscal_periods",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "organization_id",
            sa.BigInteger,
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("code", sa.Text, nullable=False),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("start_date", sa.Date, nullable=False),
        sa.Column("end_date", sa.Date, nullable=False),
        sa.Column("status", sa.String(20), server_default="open", nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True)),
        sa.Column("closed_by", sa.BigInteger, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("notes", sa.Text),
        *_ts_columns(),
        sa.UniqueConstraint("organization_id", "code", name="uq_fiscal_period_org_code"),
    )
    op.create_index("ix_fiscal_period_org", "fiscal_periods", ["organization_id"])
    op.create_index("ix_fiscal_period_dates", "fiscal_periods", ["start_date", "end_date"])

    # ── accounts (chart of accounts) ────────────────────────────────────
    op.create_table(
        "accounts",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "organization_id",
            sa.BigInteger,
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("code", sa.Text, nullable=False),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("account_type", sa.String(20), nullable=False),
        sa.Column("account_kind", sa.String(30), server_default="other", nullable=False),
        sa.Column("parent_id", sa.BigInteger, sa.ForeignKey("accounts.id", ondelete="SET NULL")),
        sa.Column("is_active", sa.Boolean, server_default="true", nullable=False),
        sa.Column("notes", sa.Text),
        *_ts_columns(),
        sa.UniqueConstraint("organization_id", "code", name="uq_account_org_code"),
    )
    op.create_index("ix_account_org", "accounts", ["organization_id"])
    op.create_index("ix_account_type", "accounts", ["account_type"])
    op.create_index("ix_account_kind", "accounts", ["account_kind"])

    # ── journal_entries ─────────────────────────────────────────────────
    op.create_table(
        "journal_entries",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "organization_id",
            sa.BigInteger,
            sa.ForeignKey("organizations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("journal_number", sa.Text, nullable=False),
        sa.Column("entry_date", sa.Date, nullable=False),
        sa.Column("narration", sa.Text),
        sa.Column("status", sa.String(20), server_default="draft", nullable=False),
        sa.Column("currency", sa.String(3), server_default="USD", nullable=False),
        sa.Column(
            "fiscal_period_id",
            sa.BigInteger,
            sa.ForeignKey("fiscal_periods.id", ondelete="SET NULL"),
        ),
        sa.Column("source_type", sa.String(40)),
        sa.Column("source_id", sa.BigInteger),
        sa.Column(
            "reversal_of_id",
            sa.BigInteger,
            sa.ForeignKey("journal_entries.id", ondelete="SET NULL"),
        ),
        sa.Column(
            "reversed_by_id",
            sa.BigInteger,
            sa.ForeignKey("journal_entries.id", ondelete="SET NULL"),
        ),
        sa.Column("created_by", sa.BigInteger, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("posted_by", sa.BigInteger, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("posted_at", sa.DateTime(timezone=True)),
        *_ts_columns(),
        sa.UniqueConstraint("organization_id", "journal_number", name="uq_journal_org_number"),
    )
    op.create_index("ix_journal_org", "journal_entries", ["organization_id"])
    op.create_index("ix_journal_status", "journal_entries", ["status"])
    op.create_index("ix_journal_entry_date", "journal_entries", ["entry_date"])

    # ── journal_lines ───────────────────────────────────────────────────
    op.create_table(
        "journal_lines",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column(
            "journal_entry_id",
            sa.BigInteger,
            sa.ForeignKey("journal_entries.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "account_id",
            sa.BigInteger,
            sa.ForeignKey("accounts.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("debit", sa.Numeric(16, 2), server_default="0", nullable=False),
        sa.Column("credit", sa.Numeric(16, 2), server_default="0", nullable=False),
        sa.Column("party_type", sa.String(30)),
        sa.Column("party_id", sa.BigInteger),
        sa.Column("notes", sa.Text),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_journal_line_entry", "journal_lines", ["journal_entry_id"])
    op.create_index("ix_journal_line_account", "journal_lines", ["account_id"])
    op.create_index("ix_journal_line_party", "journal_lines", ["party_type", "party_id"])


def downgrade() -> None:
    op.drop_table("journal_lines")
    op.drop_table("journal_entries")
    op.drop_table("accounts")
    op.drop_table("fiscal_periods")
