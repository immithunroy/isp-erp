"""Phase 10 — Accounting tests: chart of accounts, fiscal periods,
double-entry journals (balanced posting, immutability, reversal),
ledger, receivables/payables, and financial reports.

All records are committed into a shared in-memory SQLite engine, so
helpers are idempotent and data is namespaced with ACC-* prefixes.
"""

from __future__ import annotations

import pytest

ORG = 1
PREFIX = "ACC"


def _make_account(seeded_client, auth_headers, code, name, account_type, kind="other"):
    existing = seeded_client.get(
        f"/api/v1/accounting/accounts?search={code}&organization_id={ORG}",
        headers=auth_headers,
    ).json()["items"]
    for row in existing:
        if row["code"] == code:
            return row
    resp = seeded_client.post(
        "/api/v1/accounting/accounts",
        json={
            "organization_id": ORG,
            "code": code,
            "name": name,
            "account_type": account_type,
            "account_kind": kind,
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.fixture()
def chart(seeded_client, auth_headers):
    return {
        "cash": _make_account(seeded_client, auth_headers, "1000", "Cash", "asset", "cash"),
        "bank": _make_account(seeded_client, auth_headers, "1010", "Bank", "asset", "bank"),
        "ar": _make_account(
            seeded_client,
            auth_headers,
            "1100",
            "Accounts Receivable",
            "asset",
            "accounts_receivable",
        ),
        "ap": _make_account(
            seeded_client, auth_headers, "2000", "Accounts Payable", "liability", "accounts_payable"
        ),
        "equity": _make_account(seeded_client, auth_headers, "3000", "Opening Equity", "equity"),
        "income": _make_account(seeded_client, auth_headers, "4000", "Service Income", "income"),
        "expense": _make_account(
            seeded_client, auth_headers, "5000", "Operating Expense", "expense"
        ),
    }


def _make_journal(
    seeded_client, auth_headers, number, lines, entry_date="2026-01-15", narration=None
):
    resp = seeded_client.post(
        "/api/v1/accounting/journals",
        json={
            "organization_id": ORG,
            "journal_number": number,
            "entry_date": entry_date,
            "narration": narration or number,
            "lines": lines,
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _post(seeded_client, auth_headers, journal_id):
    resp = seeded_client.post(
        f"/api/v1/accounting/journals/{journal_id}/post", headers=auth_headers
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


# ── Chart of accounts ──────────────────────────────────────────────────


def test_account_create_duplicate_code_conflict(seeded_client, auth_headers, chart):
    resp = seeded_client.post(
        "/api/v1/accounting/accounts",
        json={"organization_id": ORG, "code": "1000", "name": "Dup", "account_type": "asset"},
        headers=auth_headers,
    )
    assert resp.status_code == 409, resp.text


def test_account_invalid_type_rejected(seeded_client, auth_headers):
    resp = seeded_client.post(
        "/api/v1/accounting/accounts",
        json={"organization_id": ORG, "code": "ACC-BAD-1", "name": "Bad", "account_type": "banana"},
        headers=auth_headers,
    )
    assert resp.status_code == 422, resp.text


def test_account_delete_blocked_when_used(seeded_client, auth_headers, chart):
    _post_journal(seeded_client, auth_headers, chart, "ACC-J-DEL-1")
    resp = seeded_client.delete(
        f"/api/v1/accounting/accounts/{chart['bank']['id']}", headers=auth_headers
    )
    assert resp.status_code == 409, resp.text


# ── Journals ───────────────────────────────────────────────────────────


def _post_journal(
    seeded_client, auth_headers, chart, number, amount=1000.0, entry_date="2026-01-15"
):
    existing = seeded_client.get(
        f"/api/v1/accounting/journals?search={number}", headers=auth_headers
    ).json()["items"]
    for row in existing:
        if row["journal_number"] == number:
            return row
    entry = _make_journal(
        seeded_client,
        auth_headers,
        number,
        [
            {"account_id": chart["bank"]["id"], "debit": amount},
            {"account_id": chart["equity"]["id"], "credit": amount},
        ],
        entry_date=entry_date,
    )
    return _post(seeded_client, auth_headers, entry["id"])


def test_journal_post_balanced(seeded_client, auth_headers, chart):
    entry = _post_journal(seeded_client, auth_headers, chart, "ACC-J-001", 2500.0)
    assert entry["status"] == "posted"
    assert entry["total_debit"] == 2500.0
    assert entry["total_credit"] == 2500.0
    assert entry["posted_at"] is not None


def test_journal_unbalanced_rejected_at_post(seeded_client, auth_headers, chart):
    entry = _make_journal(
        seeded_client,
        auth_headers,
        "ACC-J-UNBAL-1",
        [
            {"account_id": chart["cash"]["id"], "debit": 100.0},
            {"account_id": chart["income"]["id"], "credit": 90.0},
        ],
    )
    resp = seeded_client.post(
        f"/api/v1/accounting/journals/{entry['id']}/post", headers=auth_headers
    )
    assert resp.status_code == 422, resp.text


def test_journal_line_both_sides_rejected(seeded_client, auth_headers, chart):
    resp = seeded_client.post(
        "/api/v1/accounting/journals",
        json={
            "organization_id": ORG,
            "journal_number": "ACC-J-BOTH-1",
            "entry_date": "2026-01-15",
            "lines": [{"account_id": chart["cash"]["id"], "debit": 10, "credit": 10}],
        },
        headers=auth_headers,
    )
    assert resp.status_code == 422, resp.text


def test_posted_journal_is_immutable(seeded_client, auth_headers, chart):
    entry = _post_journal(seeded_client, auth_headers, chart, "ACC-J-IMMUT-1", 500.0)
    put = seeded_client.put(
        f"/api/v1/accounting/journals/{entry['id']}",
        json={"narration": "tamper"},
        headers=auth_headers,
    )
    assert put.status_code == 409, put.text
    delete = seeded_client.delete(
        f"/api/v1/accounting/journals/{entry['id']}", headers=auth_headers
    )
    assert delete.status_code == 409, delete.text
    repost = seeded_client.post(
        f"/api/v1/accounting/journals/{entry['id']}/post", headers=auth_headers
    )
    assert repost.status_code == 409, repost.text


def test_draft_journal_can_be_edited_and_deleted(seeded_client, auth_headers, chart):
    entry = _make_journal(
        seeded_client,
        auth_headers,
        "ACC-J-DRAFT-1",
        [
            {"account_id": chart["cash"]["id"], "debit": 42.0},
            {"account_id": chart["income"]["id"], "credit": 42.0},
        ],
    )
    put = seeded_client.put(
        f"/api/v1/accounting/journals/{entry['id']}",
        json={
            "narration": "edited",
            "lines": [
                {"account_id": chart["cash"]["id"], "debit": 43.0},
                {"account_id": chart["income"]["id"], "credit": 43.0},
            ],
        },
        headers=auth_headers,
    )
    assert put.status_code == 200, put.text
    assert put.json()["total_debit"] == 43.0
    delete = seeded_client.delete(
        f"/api/v1/accounting/journals/{entry['id']}", headers=auth_headers
    )
    assert delete.status_code == 204, delete.text


def test_reversal_cancels_original(seeded_client, auth_headers, chart):
    entry = _post_journal(seeded_client, auth_headers, chart, "ACC-J-REV-1", 700.0)
    resp = seeded_client.post(
        f"/api/v1/accounting/journals/{entry['id']}/reverse",
        json={"journal_number": "ACC-J-REV-1-R", "entry_date": "2026-01-20"},
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    reversal = resp.json()
    assert reversal["status"] == "posted"
    assert reversal["reversal_of_id"] == entry["id"]
    by_account = {ln["account_id"]: ln for ln in reversal["lines"]}
    assert by_account[chart["bank"]["id"]]["credit"] == 700.0
    assert by_account[chart["equity"]["id"]]["debit"] == 700.0
    original = seeded_client.get(
        f"/api/v1/accounting/journals/{entry['id']}", headers=auth_headers
    ).json()
    assert original["status"] == "reversed"
    assert original["reversed_by_id"] == reversal["id"]


# ── Fiscal periods ─────────────────────────────────────────────────────


def test_closed_period_blocks_posting(seeded_client, auth_headers, chart):
    resp = seeded_client.post(
        "/api/v1/accounting/fiscal-periods",
        json={
            "organization_id": ORG,
            "code": "ACC-2025",
            "name": "FY 2025",
            "start_date": "2025-01-01",
            "end_date": "2025-12-31",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    close = seeded_client.post(
        f"/api/v1/accounting/fiscal-periods/{resp.json()['id']}/close", headers=auth_headers
    )
    assert close.status_code == 200, close.text
    assert close.json()["status"] == "closed"

    entry = _make_journal(
        seeded_client,
        auth_headers,
        "ACC-J-CLOSED-1",
        [
            {"account_id": chart["bank"]["id"], "debit": 10.0},
            {"account_id": chart["equity"]["id"], "credit": 10.0},
        ],
        entry_date="2025-06-15",
    )
    post = seeded_client.post(
        f"/api/v1/accounting/journals/{entry['id']}/post", headers=auth_headers
    )
    assert post.status_code == 409, post.text


def test_period_overlap_rejected(seeded_client, auth_headers):
    resp = seeded_client.post(
        "/api/v1/accounting/fiscal-periods",
        json={
            "organization_id": ORG,
            "code": "ACC-2025-B",
            "name": "Overlap",
            "start_date": "2025-06-01",
            "end_date": "2026-05-31",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 409, resp.text


# ── Ledger, subledgers, reports ────────────────────────────────────────


def _seed_report_data(seeded_client, auth_headers, chart):
    """Idempotent: only seeds once (ACC-J-RPT-1 guard)."""
    existing = seeded_client.get(
        "/api/v1/accounting/journals?search=ACC-J-RPT-1", headers=auth_headers
    ).json()["items"]
    if existing:
        return
    # Income: AR (customer 77) 5000
    _post(
        seeded_client,
        auth_headers,
        _make_journal(
            seeded_client,
            auth_headers,
            "ACC-J-RPT-1",
            [
                {
                    "account_id": chart["ar"]["id"],
                    "debit": 5000.0,
                    "party_type": "customer",
                    "party_id": 77,
                },
                {"account_id": chart["income"]["id"], "credit": 5000.0},
            ],
            entry_date="2026-02-01",
        )["id"],
    )
    # Cash receipt from that customer 2000
    _post(
        seeded_client,
        auth_headers,
        _make_journal(
            seeded_client,
            auth_headers,
            "ACC-J-RPT-2",
            [
                {"account_id": chart["cash"]["id"], "debit": 2000.0},
                {
                    "account_id": chart["ar"]["id"],
                    "credit": 2000.0,
                    "party_type": "customer",
                    "party_id": 77,
                },
            ],
            entry_date="2026-02-05",
        )["id"],
    )
    # Expense on credit from supplier 55: 1200
    _post(
        seeded_client,
        auth_headers,
        _make_journal(
            seeded_client,
            auth_headers,
            "ACC-J-RPT-3",
            [
                {"account_id": chart["expense"]["id"], "debit": 1200.0},
                {
                    "account_id": chart["ap"]["id"],
                    "credit": 1200.0,
                    "party_type": "supplier",
                    "party_id": 55,
                },
            ],
            entry_date="2026-02-10",
        )["id"],
    )
    # Pay supplier 1200 in full
    _post(
        seeded_client,
        auth_headers,
        _make_journal(
            seeded_client,
            auth_headers,
            "ACC-J-RPT-4",
            [
                {
                    "account_id": chart["ap"]["id"],
                    "debit": 1200.0,
                    "party_type": "supplier",
                    "party_id": 55,
                },
                {"account_id": chart["bank"]["id"], "credit": 1200.0},
            ],
            entry_date="2026-02-12",
        )["id"],
    )


def test_ledger_running_balance(seeded_client, auth_headers, chart):
    _seed_report_data(seeded_client, auth_headers, chart)
    resp = seeded_client.get(
        f"/api/v1/accounting/accounts/{chart['ar']['id']}/ledger", headers=auth_headers
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    rpt_lines = [
        ln for ln in data["lines"] if ln["journal_number"] in ("ACC-J-RPT-1", "ACC-J-RPT-2")
    ]
    assert [ln["balance"] for ln in rpt_lines] == [5000.0, 3000.0]
    assert data["closing_balance"] == 3000.0


def test_receivables_and_payables(seeded_client, auth_headers, chart):
    _seed_report_data(seeded_client, auth_headers, chart)
    recv = seeded_client.get(
        f"/api/v1/accounting/reports/receivables?organization_id={ORG}", headers=auth_headers
    ).json()
    mine = [r for r in recv if r["party_id"] == 77]
    assert len(mine) == 1 and mine[0]["outstanding"] == 3000.0
    pay = seeded_client.get(
        f"/api/v1/accounting/reports/payables?organization_id={ORG}", headers=auth_headers
    ).json()
    # Supplier 55 was paid in full, so no outstanding row remains.
    assert [r for r in pay if r["party_id"] == 55] == []


def test_income_statement_and_trial_balance(seeded_client, auth_headers, chart):
    _seed_report_data(seeded_client, auth_headers, chart)
    inc = seeded_client.get(
        f"/api/v1/accounting/reports/income-statement?organization_id={ORG}"
        "&date_from=2026-02-01&date_to=2026-02-28",
        headers=auth_headers,
    ).json()
    assert inc["total_income"] == 5000.0
    assert inc["total_expenses"] == 1200.0
    assert inc["net_income"] == 3800.0

    tb = seeded_client.get(
        f"/api/v1/accounting/reports/trial-balance?organization_id={ORG}", headers=auth_headers
    ).json()
    assert tb["total_debit"] == tb["total_credit"]


def test_balance_sheet_balances(seeded_client, auth_headers, chart):
    _seed_report_data(seeded_client, auth_headers, chart)
    bs = seeded_client.get(
        f"/api/v1/accounting/reports/balance-sheet?organization_id={ORG}", headers=auth_headers
    ).json()
    assert bs["balances"] is True
    assert (
        bs["total_assets"] == bs["total_liabilities"] + bs["total_equity"] + bs["retained_earnings"]
    )
