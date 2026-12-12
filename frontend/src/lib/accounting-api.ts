import { apiFetch } from "./api";
import { type ListParams, buildParams, type Page } from "./core-api";

export type { Page };

// ---------- Chart of accounts ----------
export interface Account {
  id: number;
  organization_id: number;
  code: string;
  name: string;
  account_type: string;
  account_kind: string;
  parent_id: number | null;
  is_active: boolean;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface AccountCreate {
  organization_id: number;
  code: string;
  name: string;
  account_type: string;
  account_kind?: string;
  parent_id?: number | null;
  is_active?: boolean;
  notes?: string | null;
}

export function listAccounts(params: ListParams = {}): Promise<Page<Account>> {
  return apiFetch<Page<Account>>(`/accounting/accounts${buildParams(params)}`);
}

export function createAccount(body: AccountCreate): Promise<Account> {
  return apiFetch<Account>("/accounting/accounts", { method: "POST", body });
}

export function deleteAccount(id: number): Promise<void> {
  return apiFetch<void>(`/accounting/accounts/${id}`, { method: "DELETE" });
}

// ---------- Journals ----------
export interface JournalLineIn {
  account_id: number;
  debit: number;
  credit: number;
  party_type?: string | null;
  party_id?: number | null;
  notes?: string | null;
}

export interface JournalLine extends JournalLineIn {
  id: number;
  journal_entry_id: number;
  account_code: string | null;
  account_name: string | null;
}

export interface JournalEntry {
  id: number;
  organization_id: number;
  journal_number: string;
  entry_date: string;
  narration: string | null;
  status: string;
  currency: string;
  fiscal_period_id: number | null;
  source_type: string | null;
  source_id: number | null;
  reversal_of_id: number | null;
  reversed_by_id: number | null;
  created_by: number | null;
  posted_by: number | null;
  posted_at: string | null;
  total_debit: number;
  total_credit: number;
  lines: JournalLine[];
  created_at: string;
  updated_at: string;
}

export interface JournalCreate {
  organization_id: number;
  journal_number: string;
  entry_date: string;
  narration?: string | null;
  currency?: string;
  source_type?: string | null;
  source_id?: number | null;
  lines: JournalLineIn[];
}

export function listJournals(params: ListParams = {}): Promise<Page<JournalEntry>> {
  return apiFetch<Page<JournalEntry>>(`/accounting/journals${buildParams(params)}`);
}

export function createJournal(body: JournalCreate): Promise<JournalEntry> {
  return apiFetch<JournalEntry>("/accounting/journals", { method: "POST", body });
}

export function postJournal(id: number): Promise<JournalEntry> {
  return apiFetch<JournalEntry>(`/accounting/journals/${id}/post`, { method: "POST" });
}

export function reverseJournal(
  id: number,
  body: { journal_number: string; entry_date: string; narration?: string | null },
): Promise<JournalEntry> {
  return apiFetch<JournalEntry>(`/accounting/journals/${id}/reverse`, { method: "POST", body });
}

export function deleteJournal(id: number): Promise<void> {
  return apiFetch<void>(`/accounting/journals/${id}`, { method: "DELETE" });
}

// ---------- Reports ----------
export interface TrialBalanceRow {
  account_id: number;
  account_code: string;
  account_name: string;
  account_type: string;
  total_debit: number;
  total_credit: number;
  balance: number;
}

export interface TrialBalance {
  organization_id: number;
  as_of: string | null;
  rows: TrialBalanceRow[];
  total_debit: number;
  total_credit: number;
}

export interface IncomeStatement {
  organization_id: number;
  date_from: string | null;
  date_to: string | null;
  income: TrialBalanceRow[];
  total_income: number;
  expenses: TrialBalanceRow[];
  total_expenses: number;
  net_income: number;
}

export interface PartyBalance {
  party_type: string | null;
  party_id: number | null;
  account_id: number;
  account_code: string;
  outstanding: number;
}

export function getTrialBalance(organizationId: number): Promise<TrialBalance> {
  return apiFetch<TrialBalance>(`/accounting/reports/trial-balance?organization_id=${organizationId}`);
}

export function getIncomeStatement(organizationId: number): Promise<IncomeStatement> {
  return apiFetch<IncomeStatement>(`/accounting/reports/income-statement?organization_id=${organizationId}`);
}

export function getReceivables(organizationId: number): Promise<PartyBalance[]> {
  return apiFetch<PartyBalance[]>(`/accounting/reports/receivables?organization_id=${organizationId}`);
}

export function getPayables(organizationId: number): Promise<PartyBalance[]> {
  return apiFetch<PartyBalance[]>(`/accounting/reports/payables?organization_id=${organizationId}`);
}
