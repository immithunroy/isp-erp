import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "../lib/auth";
import { listOrganizations } from "../lib/core-api";
import {
  type Account,
  type JournalEntry,
  type JournalLineIn,
  createAccount,
  createJournal,
  deleteAccount,
  deleteJournal,
  getIncomeStatement,
  getPayables,
  getReceivables,
  getTrialBalance,
  listAccounts,
  listJournals,
  postJournal,
  reverseJournal,
} from "../lib/accounting-api";
import { Button } from "../components/Button";
import { Input } from "../components/Input";
import { Modal } from "../components/Modal";
import { Badge } from "../components/Badge";
import { Pagination, Table, TableBody, TableHead, Tr, Th, Td } from "../components/Table";
import { EmptyState, ErrorState, Field, LoadingState, NoAccess, PageHeader, ServerError } from "../components/ui";

const PAGE_SIZE = 20;
const TYPES = ["asset", "liability", "equity", "income", "expense"];
const KINDS = ["cash", "bank", "accounts_receivable", "accounts_payable", "inventory", "other"];
const selectClass = "h-9 w-full rounded-md border border-slate-300 bg-white px-3 text-sm";

type Tab = "accounts" | "journals" | "reports";

const money = (v: number) =>
  v.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export function Accounting() {
  const { hasPermission } = useAuth();
  const qc = useQueryClient();
  const [tab, setTab] = useState<Tab>("accounts");
  const [orgId, setOrgId] = useState<number | null>(null);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [accountModal, setAccountModal] = useState(false);
  const [journalModal, setJournalModal] = useState(false);

  const canRead = hasPermission("accounting:accounts:read") || hasPermission("accounting:journals:read");
  const canWriteAccounts = hasPermission("accounting:accounts:write");
  const canWriteJournals = hasPermission("accounting:journals:write");
  const canPost = hasPermission("accounting:journals:post");

  const orgsQ = useQuery({
    queryKey: ["organizations", "accounting"],
    queryFn: () => listOrganizations({ page: 1, page_size: 200 }),
    enabled: canRead,
  });
  useEffect(() => {
    if (orgId === null && orgsQ.data?.items[0]) setOrgId(orgsQ.data.items[0].id);
  }, [orgsQ.data, orgId]);

  const accountsQ = useQuery({
    queryKey: ["accounts", orgId, page, search],
    queryFn: () => listAccounts({ page, page_size: PAGE_SIZE, search, organization_id: orgId ?? undefined }),
    enabled: canRead && orgId !== null,
  });
  const allAccountsQ = useQuery({
    queryKey: ["accounts", "all", orgId],
    queryFn: () => listAccounts({ page: 1, page_size: 200, organization_id: orgId ?? undefined }),
    enabled: canRead && orgId !== null,
  });
  const journalsQ = useQuery({
    queryKey: ["journals", orgId, page, search],
    queryFn: () => listJournals({ page, page_size: PAGE_SIZE, search, organization_id: orgId ?? undefined }),
    enabled: canRead && orgId !== null && tab === "journals",
  });
  const trialQ = useQuery({
    queryKey: ["trial-balance", orgId],
    queryFn: () => getTrialBalance(orgId as number),
    enabled: canRead && orgId !== null && tab === "reports",
  });
  const incomeQ = useQuery({
    queryKey: ["income-statement", orgId],
    queryFn: () => getIncomeStatement(orgId as number),
    enabled: canRead && orgId !== null && tab === "reports",
  });
  const recvQ = useQuery({
    queryKey: ["receivables", orgId],
    queryFn: () => getReceivables(orgId as number),
    enabled: canRead && orgId !== null && tab === "reports",
  });
  const payQ = useQuery({
    queryKey: ["payables", orgId],
    queryFn: () => getPayables(orgId as number),
    enabled: canRead && orgId !== null && tab === "reports",
  });

  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ["accounts"] });
    qc.invalidateQueries({ queryKey: ["journals"] });
    qc.invalidateQueries({ queryKey: ["trial-balance"] });
    qc.invalidateQueries({ queryKey: ["income-statement"] });
    qc.invalidateQueries({ queryKey: ["receivables"] });
    qc.invalidateQueries({ queryKey: ["payables"] });
  };
  const postM = useMutation({ mutationFn: (id: number) => postJournal(id), onSuccess: invalidate });
  const reverseM = useMutation({
    mutationFn: (j: JournalEntry) =>
      reverseJournal(j.id, {
        journal_number: `${j.journal_number}-R`,
        entry_date: new Date().toISOString().slice(0, 10),
        narration: `Reversal of ${j.journal_number}`,
      }),
    onSuccess: invalidate,
  });
  const deleteJournalM = useMutation({ mutationFn: (id: number) => deleteJournal(id), onSuccess: invalidate });
  const deleteAccountM = useMutation({ mutationFn: (id: number) => deleteAccount(id), onSuccess: invalidate });

  if (!canRead) return <NoAccess />;

  const accounts = allAccountsQ.data?.items ?? [];

  return (
    <div className="mx-auto max-w-6xl space-y-4 p-6">
      <PageHeader
        title="Accounting"
        subtitle="Chart of accounts, double-entry journals, ledger and financial reports. Posted entries are immutable — correct them with a reversal."
        action={
          tab === "accounts" && canWriteAccounts ? (
            <Button onClick={() => setAccountModal(true)}>Add account</Button>
          ) : tab === "journals" && canWriteJournals ? (
            <Button onClick={() => setJournalModal(true)}>New journal</Button>
          ) : undefined
        }
      />

      <div className="flex flex-wrap items-center gap-2">
        <select className="h-9 rounded-md border border-slate-300 bg-white px-3 text-sm" value={orgId ?? ""} onChange={(e) => { setOrgId(Number(e.target.value)); setPage(1); }}>
          {(orgsQ.data?.items ?? []).map((o) => (
            <option key={o.id} value={o.id}>{o.name}</option>
          ))}
        </select>
        {(["accounts", "journals", "reports"] as Tab[]).map((t) => (
          <Button key={t} variant={tab === t ? "primary" : "secondary"} size="sm" onClick={() => { setTab(t); setPage(1); }}>
            {t === "accounts" ? "Chart of accounts" : t === "journals" ? "Journals" : "Reports"}
          </Button>
        ))}
        {tab !== "reports" && (
          <Input placeholder="Search..." value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} className="max-w-xs" />
        )}
      </div>

      {tab === "accounts" && (
        accountsQ.isLoading ? <LoadingState /> : accountsQ.isError ? <ErrorState error={accountsQ.error} /> :
        accountsQ.data && accountsQ.data.items.length > 0 ? (
          <div className="space-y-2">
            <Table>
              <TableHead><Tr><Th>Code</Th><Th>Name</Th><Th>Type</Th><Th>Kind</Th><Th>Status</Th>{canWriteAccounts && <Th className="text-right">Actions</Th>}</Tr></TableHead>
              <TableBody>
                {accountsQ.data.items.map((a) => (
                  <Tr key={a.id}>
                    <Td className="font-mono text-xs font-medium">{a.code}</Td>
                    <Td>{a.name}</Td>
                    <Td><Badge>{a.account_type}</Badge></Td>
                    <Td>{a.account_kind}</Td>
                    <Td>{a.is_active ? "Active" : "Inactive"}</Td>
                    {canWriteAccounts && (
                      <Td className="text-right">
                        <Button variant="ghost" size="sm" className="text-red-600" onClick={() => { if (window.confirm(`Delete account ${a.code}?`)) deleteAccountM.mutate(a.id); }}>Delete</Button>
                      </Td>
                    )}
                  </Tr>
                ))}
              </TableBody>
            </Table>
            <Pagination page={accountsQ.data.page} pages={accountsQ.data.pages} total={accountsQ.data.total} onPage={setPage} />
          </div>
        ) : <EmptyState text="No accounts yet. Add the chart of accounts to get started." />
      )}

      {tab === "journals" && (
        journalsQ.isLoading ? <LoadingState /> : journalsQ.isError ? <ErrorState error={journalsQ.error} /> :
        journalsQ.data && journalsQ.data.items.length > 0 ? (
          <div className="space-y-2">
            <Table>
              <TableHead><Tr><Th>Number</Th><Th>Date</Th><Th>Narration</Th><Th>Debit</Th><Th>Credit</Th><Th>Status</Th><Th className="text-right">Actions</Th></Tr></TableHead>
              <TableBody>
                {journalsQ.data.items.map((j) => (
                  <Tr key={j.id}>
                    <Td className="font-mono text-xs font-medium">{j.journal_number}</Td>
                    <Td>{j.entry_date}</Td>
                    <Td className="max-w-xs truncate">{j.narration ?? "—"}</Td>
                    <Td>{money(j.total_debit)}</Td>
                    <Td>{money(j.total_credit)}</Td>
                    <Td><Badge>{j.status}</Badge></Td>
                    <Td className="text-right">
                      {j.status === "draft" && canPost && <Button variant="ghost" size="sm" onClick={() => postM.mutate(j.id)}>Post</Button>}
                      {j.status === "draft" && canWriteJournals && <Button variant="ghost" size="sm" className="text-red-600" onClick={() => { if (window.confirm(`Delete draft ${j.journal_number}?`)) deleteJournalM.mutate(j.id); }}>Delete</Button>}
                      {j.status === "posted" && canPost && <Button variant="ghost" size="sm" onClick={() => { if (window.confirm(`Reverse ${j.journal_number}?`)) reverseM.mutate(j); }}>Reverse</Button>}
                    </Td>
                  </Tr>
                ))}
              </TableBody>
            </Table>
            <Pagination page={journalsQ.data.page} pages={journalsQ.data.pages} total={journalsQ.data.total} onPage={setPage} />
          </div>
        ) : <EmptyState text="No journal entries yet." />
      )}

      {tab === "reports" && (
        <div className="space-y-6">
          {trialQ.isLoading || incomeQ.isLoading ? <LoadingState /> : trialQ.isError || incomeQ.isError ? (
            <ErrorState error={trialQ.error ?? incomeQ.error} />
          ) : (
            <>
              <section>
                <h2 className="mb-2 font-semibold">Trial balance</h2>
                <Table>
                  <TableHead><Tr><Th>Code</Th><Th>Account</Th><Th>Type</Th><Th className="text-right">Debit</Th><Th className="text-right">Credit</Th></Tr></TableHead>
                  <TableBody>
                    {(trialQ.data?.rows ?? []).map((r) => (
                      <Tr key={r.account_id}><Td className="font-mono text-xs">{r.account_code}</Td><Td>{r.account_name}</Td><Td>{r.account_type}</Td><Td className="text-right">{r.total_debit ? money(r.total_debit) : "—"}</Td><Td className="text-right">{r.total_credit ? money(r.total_credit) : "—"}</Td></Tr>
                    ))}
                    <Tr><Td /><Td className="font-semibold">Total</Td><Td /><Td className="text-right font-semibold">{money(trialQ.data?.total_debit ?? 0)}</Td><Td className="text-right font-semibold">{money(trialQ.data?.total_credit ?? 0)}</Td></Tr>
                  </TableBody>
                </Table>
              </section>
              <section>
                <h2 className="mb-2 font-semibold">Income statement</h2>
                <p className="text-sm text-slate-600">
                  Income {money(incomeQ.data?.total_income ?? 0)} − Expenses {money(incomeQ.data?.total_expenses ?? 0)} ={" "}
                  <span className="font-semibold">Net {money(incomeQ.data?.net_income ?? 0)}</span>
                </p>
              </section>
              <section>
                <h2 className="mb-2 font-semibold">Receivables (outstanding)</h2>
                {(recvQ.data ?? []).length === 0 ? <EmptyState text="Nothing outstanding." /> : (
                  <Table><TableHead><Tr><Th>Party</Th><Th>Account</Th><Th className="text-right">Outstanding</Th></Tr></TableHead>
                  <TableBody>{(recvQ.data ?? []).map((r, i) => <Tr key={i}><Td>{r.party_type} #{r.party_id ?? "—"}</Td><Td>{r.account_code}</Td><Td className="text-right">{money(r.outstanding)}</Td></Tr>)}</TableBody></Table>
                )}
              </section>
              <section>
                <h2 className="mb-2 font-semibold">Payables (outstanding)</h2>
                {(payQ.data ?? []).length === 0 ? <EmptyState text="Nothing outstanding." /> : (
                  <Table><TableHead><Tr><Th>Party</Th><Th>Account</Th><Th className="text-right">Outstanding</Th></Tr></TableHead>
                  <TableBody>{(payQ.data ?? []).map((r, i) => <Tr key={i}><Td>{r.party_type} #{r.party_id ?? "—"}</Td><Td>{r.account_code}</Td><Td className="text-right">{money(r.outstanding)}</Td></Tr>)}</TableBody></Table>
                )}
              </section>
            </>
          )}
        </div>
      )}

      {accountModal && orgId !== null && (
        <AccountForm orgId={orgId} onClose={() => setAccountModal(false)} onDone={() => { setAccountModal(false); invalidate(); }} />
      )}
      {journalModal && orgId !== null && (
        <JournalForm orgId={orgId} accounts={accounts} onClose={() => setJournalModal(false)} onDone={() => { setJournalModal(false); invalidate(); }} />
      )}
    </div>
  );
}

function AccountForm({ orgId, onClose, onDone }: { orgId: number; accounts?: Account[]; onClose: () => void; onDone: () => void }) {
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [type, setType] = useState("asset");
  const [kind, setKind] = useState("other");
  const m = useMutation({
    mutationFn: () => createAccount({ organization_id: orgId, code: code.trim(), name: name.trim(), account_type: type, account_kind: kind }),
    onSuccess: onDone,
  });
  return (
    <Modal open onClose={onClose} title="Add account" footer={<>
      <Button variant="secondary" onClick={onClose}>Cancel</Button>
      <Button onClick={() => m.mutate()} disabled={m.isPending || !code.trim() || !name.trim()}>{m.isPending ? "Saving..." : "Save"}</Button>
    </>}>
      <div className="space-y-4">
        <Field label="Code"><Input value={code} onChange={(e) => setCode(e.target.value)} placeholder="e.g. 1010" /></Field>
        <Field label="Name"><Input value={name} onChange={(e) => setName(e.target.value)} /></Field>
        <Field label="Type"><select className={selectClass} value={type} onChange={(e) => setType(e.target.value)}>{TYPES.map((t) => <option key={t}>{t}</option>)}</select></Field>
        <Field label="Kind"><select className={selectClass} value={kind} onChange={(e) => setKind(e.target.value)}>{KINDS.map((k) => <option key={k}>{k}</option>)}</select></Field>
        <ServerError error={m.error} />
      </div>
    </Modal>
  );
}

function JournalForm({ orgId, accounts, onClose, onDone }: { orgId: number; accounts: Account[]; onClose: () => void; onDone: () => void }) {
  const [number, setNumber] = useState("");
  const [date, setDate] = useState(new Date().toISOString().slice(0, 10));
  const [narration, setNarration] = useState("");
  const [lines, setLines] = useState<JournalLineIn[]>([
    { account_id: 0, debit: 0, credit: 0 },
    { account_id: 0, debit: 0, credit: 0 },
  ]);
  const update = (i: number, patch: Partial<JournalLineIn>) =>
    setLines((ls) => ls.map((ln, idx) => (idx === i ? { ...ln, ...patch } : ln)));
  const totalDebit = lines.reduce((s, l) => s + (Number(l.debit) || 0), 0);
  const totalCredit = lines.reduce((s, l) => s + (Number(l.credit) || 0), 0);
  const m = useMutation({
    mutationFn: () => createJournal({ organization_id: orgId, journal_number: number.trim(), entry_date: date, narration: narration.trim() || null, lines }),
    onSuccess: onDone,
  });
  const valid = number.trim() && lines.every((l) => l.account_id > 0 && (Number(l.debit) > 0) !== (Number(l.credit) > 0));
  return (
    <Modal open onClose={onClose} title="New journal entry (draft)" footer={<>
      <Button variant="secondary" onClick={onClose}>Cancel</Button>
      <Button onClick={() => m.mutate()} disabled={m.isPending || !valid}>{m.isPending ? "Saving..." : "Save draft"}</Button>
    </>}>
      <div className="space-y-4">
        <Field label="Journal number"><Input value={number} onChange={(e) => setNumber(e.target.value)} placeholder="e.g. JV-2026-001" /></Field>
        <Field label="Date"><Input type="date" value={date} onChange={(e) => setDate(e.target.value)} /></Field>
        <Field label="Narration"><Input value={narration} onChange={(e) => setNarration(e.target.value)} /></Field>
        <div className="space-y-2">
          {lines.map((ln, i) => (
            <div key={i} className="flex items-center gap-2">
              <select className={selectClass} value={ln.account_id} onChange={(e) => update(i, { account_id: Number(e.target.value) })}>
                <option value={0}>— Account —</option>
                {accounts.map((a) => <option key={a.id} value={a.id}>{a.code} · {a.name}</option>)}
              </select>
              <Input type="number" min="0" step="0.01" placeholder="Debit" value={ln.debit || ""} onChange={(e) => update(i, { debit: Number(e.target.value), credit: 0 })} className="max-w-28" />
              <Input type="number" min="0" step="0.01" placeholder="Credit" value={ln.credit || ""} onChange={(e) => update(i, { credit: Number(e.target.value), debit: 0 })} className="max-w-28" />
              <Button variant="ghost" size="sm" onClick={() => setLines((ls) => ls.filter((_, idx) => idx !== i))} disabled={lines.length <= 2}>×</Button>
            </div>
          ))}
          <Button variant="secondary" size="sm" onClick={() => setLines((ls) => [...ls, { account_id: 0, debit: 0, credit: 0 }])}>Add line</Button>
          <p className="text-xs text-slate-500">Debit {money(totalDebit)} · Credit {money(totalCredit)}{Math.abs(totalDebit - totalCredit) > 0.004 ? " — out of balance (can still save as draft)" : ""}</p>
        </div>
        <ServerError error={m.error} />
      </div>
    </Modal>
  );
}
