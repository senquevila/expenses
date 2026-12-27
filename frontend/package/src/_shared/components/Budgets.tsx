"use client";

import { AlertTriangle, RefreshCw, Sparkles } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { parseApiError } from "@/_libs/api/error";
import type { Account } from "@/_models/account.model";
import type { Budget, BudgetStatus } from "@/_models/budget.model";
import type { Period } from "@/_models/period.model";
import { accountService } from "@/_services/account.service";
import { budgetService } from "@/_services/budget.service";
import { periodService } from "@/_services/period.service";

export const fmtAmount = (v: number) =>
  v.toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

const periodLabel = (p: Period) =>
  `${p.year}-${String(p.month).padStart(2, "0")}`;

/** Spent vs budget bar: red when the month-end projection goes over budget. */
export function BudgetBar({
  percentage,
  overBudget,
}: {
  percentage: number | null;
  overBudget: boolean;
}) {
  const color = overBudget
    ? "bg-red-500"
    : (percentage ?? 0) >= 80
      ? "bg-amber-500"
      : "bg-emerald-500";
  return (
    <div className="w-full bg-zinc-100 rounded-full h-1.5">
      <div
        className={`h-1.5 rounded-full transition-all ${color}`}
        style={{
          width: `${Math.min(percentage ?? (overBudget ? 100 : 0), 100)}%`,
        }}
      />
    </div>
  );
}

/** Dashboard card: how much of the period's budget is used and where it is heading. */
export function BudgetCard({ periodId }: { periodId: number }) {
  const [status, setStatus] = useState<BudgetStatus | null | undefined>();

  useEffect(() => {
    let cancelled = false;
    setStatus(undefined);
    budgetService
      .getByPeriod(periodId)
      .then((b) => (b ? budgetService.getStatus(b.id) : null))
      .then((s) => !cancelled && setStatus(s))
      .catch(() => !cancelled && setStatus(null));
    return () => {
      cancelled = true;
    };
  }, [periodId]);

  if (status === undefined) return null;

  const overCount = status?.accounts.filter((a) => a.over_budget).length ?? 0;
  return (
    <Link
      href="/budgets"
      className="block bg-white p-5 rounded-lg shadow-sm hover:shadow transition-shadow"
    >
      <p className="text-xs text-zinc-500 uppercase tracking-wide mb-2">
        Budget
      </p>
      {!status ? (
        <p className="text-sm text-zinc-500">
          No budget for this period yet. Generate one from the last 3 closed
          periods.
        </p>
      ) : (
        <>
          <div className="flex flex-wrap items-baseline justify-between gap-2 mb-2">
            <p className="text-sm">
              <span className="text-2xl font-bold">
                {status.percentage != null
                  ? `${status.percentage.toFixed(0)}%`
                  : "—"}
              </span>{" "}
              <span className="text-zinc-500">
                used of {status.currency} {fmtAmount(status.budget)}
              </span>
            </p>
            <p
              className={`text-sm ${status.over_budget ? "text-red-600 font-semibold" : "text-zinc-500"}`}
            >
              Projected: {status.currency} {fmtAmount(status.projected)}
            </p>
          </div>
          <BudgetBar
            percentage={status.percentage}
            overBudget={status.over_budget}
          />
          {overCount > 0 && (
            <p className="flex items-center gap-1.5 text-xs text-red-600 mt-2">
              <AlertTriangle className="size-3.5" />
              {overCount} {overCount === 1 ? "account" : "accounts"} heading
              over budget
            </p>
          )}
        </>
      )}
    </Link>
  );
}

function AmountInput({
  value,
  onSave,
}: {
  value: number;
  onSave: (amount: number) => void;
}) {
  const [text, setText] = useState(value.toFixed(2));
  useEffect(() => setText(value.toFixed(2)), [value]);

  const commit = () => {
    const amount = Number(text);
    if (text.trim() === "" || Number.isNaN(amount) || amount < 0) {
      setText(value.toFixed(2)); // ponytail: invalid input just reverts
      return;
    }
    if (amount !== value) onSave(amount);
  };

  return (
    <input
      type="number"
      min="0"
      step="0.01"
      value={text}
      onChange={(e) => setText(e.target.value)}
      onBlur={commit}
      onKeyDown={(e) => e.key === "Enter" && e.currentTarget.blur()}
      aria-label="Budget amount"
      className="w-32 border border-zinc-300 rounded-md px-2 py-1 text-right text-sm bg-white"
    />
  );
}

export default function Budgets() {
  const [periods, setPeriods] = useState<Period[]>([]);
  const [periodId, setPeriodId] = useState<number | null>(null);
  const [budget, setBudget] = useState<Budget | null>(null);
  const [status, setStatus] = useState<BudgetStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [expenseAccounts, setExpenseAccounts] = useState<Account[]>([]);

  useEffect(() => {
    accountService
      .getAll()
      .then((all) =>
        setExpenseAccounts(all.filter((a) => a.sign < 0 && a.is_valid)),
      );
  }, []);

  useEffect(() => {
    periodService.getAll().then((all) => {
      const sorted = [...all].sort((a, b) =>
        a.year !== b.year ? b.year - a.year : b.month - a.month,
      );
      setPeriods(sorted);
      const now = new Date();
      const current = sorted.find(
        (p) => p.year === now.getFullYear() && p.month === now.getMonth() + 1,
      );
      setPeriodId((current ?? sorted[0])?.id ?? null);
      if (!sorted.length) setLoading(false);
    });
  }, []);

  const load = useCallback(async (id: number) => {
    setLoading(true);
    try {
      const found = await budgetService.getByPeriod(id);
      setBudget(found);
      setStatus(found ? await budgetService.getStatus(found.id) : null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (periodId !== null) load(periodId);
  }, [periodId, load]);

  async function generate() {
    if (periodId === null) return;
    // periods is sorted newest first, so the ones after the selected period are the previous months
    const openPrevious = periods
      .slice(periods.findIndex((p) => p.id === periodId) + 1)
      .filter((p) => p.active)
      .slice(0, 3)
      .filter((p) => !p.closed);
    const warnings = [
      openPrevious.length &&
        `These previous periods are still open and will be skipped: ${openPrevious.map(periodLabel).join(", ")}.`,
      budget && "Regenerating replaces every amount with the suggestion.",
    ].filter(Boolean);
    if (
      warnings.length &&
      !window.confirm(`${warnings.join("\n\n")}\n\nContinue?`)
    )
      return;
    setGenerating(true);
    try {
      const created = await budgetService.generate(periodId);
      setBudget(created);
      setStatus(await budgetService.getStatus(created.id));
      toast.success("Budget generated from the last 3 closed periods");
    } catch (err) {
      toast.error(parseApiError(err) ?? "Could not generate the budget");
    } finally {
      setGenerating(false);
    }
  }

  async function saveAmount(account: number, amount: number) {
    if (!budget) return;
    try {
      setStatus(await budgetService.setAmount(budget.id, account, amount));
    } catch (err) {
      toast.error(parseApiError(err) ?? "Could not save the amount");
    }
  }

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <div className="flex flex-wrap justify-between items-center gap-4 mb-6">
        <h1 className="text-3xl font-bold">Budget</h1>
        <div className="flex items-center gap-3">
          <select
            value={periodId ?? ""}
            onChange={(e) => setPeriodId(Number(e.target.value))}
            aria-label="Period"
            className="border border-zinc-300 rounded-md shadow-sm px-3 py-2 bg-white text-sm"
          >
            {periods.map((p) => (
              <option key={p.id} value={p.id}>
                {periodLabel(p)}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={generate}
            disabled={periodId === null || generating}
            className="flex items-center gap-2 px-4 py-2 bg-zinc-900 text-white rounded-lg hover:bg-zinc-800 transition-colors disabled:opacity-50"
          >
            {budget ? (
              <RefreshCw
                className={`size-5 ${generating ? "animate-spin" : ""}`}
              />
            ) : (
              <Sparkles className="size-5" />
            )}
            {budget ? "Regenerate" : "Generate budget"}
          </button>
        </div>
      </div>

      {loading ? (
        <div className="py-6 text-zinc-500">Loading...</div>
      ) : !budget || !status ? (
        <p className="text-sm text-zinc-500">
          {periods.length
            ? "This period has no budget yet. Generate one: each expense account gets the median of what it spent in the last 3 closed periods."
            : "Create a period first."}
        </p>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
            <SummaryCard label="Budget" value={status.budget} status={status} />
            <SummaryCard label="Spent" value={status.spent} status={status}>
              <BudgetBar
                percentage={status.percentage}
                overBudget={status.over_budget}
              />
              <p className="text-xs text-zinc-400 mt-2">
                {status.percentage != null
                  ? `${status.percentage.toFixed(0)}% used`
                  : "Nothing budgeted"}{" "}
                · day {status.days_elapsed} of {status.days_in_month}
              </p>
            </SummaryCard>
            <SummaryCard
              label="Projected month end"
              value={status.projected}
              status={status}
              highlight={status.over_budget}
            />
          </div>

          <AddAccount
            accounts={expenseAccounts.filter(
              (a) => !status.accounts.some((row) => row.account === a.id),
            )}
            onAdd={(id) => saveAmount(id, 0)}
          />

          {status.accounts.length === 0 ? (
            <p className="text-sm text-zinc-500">
              No expense accounts had spending in the last 3 closed periods. Add
              accounts above to budget them by hand.
            </p>
          ) : (
            <div className="bg-white rounded-lg shadow overflow-x-auto">
              <table className="w-full">
                <thead className="bg-zinc-100 border-b">
                  <tr>
                    <th className="text-left px-6 py-3 font-semibold">
                      Account
                    </th>
                    <th className="text-right px-6 py-3 font-semibold">
                      Budget
                    </th>
                    <th className="text-right px-6 py-3 font-semibold">
                      Spent
                    </th>
                    <th className="px-6 py-3 font-semibold w-48">Used</th>
                    <th className="text-right px-6 py-3 font-semibold">
                      Projected
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {status.accounts.map((a) => (
                    <tr key={a.account} className="border-b hover:bg-zinc-50">
                      <td className="px-6 py-3">
                        <span className="flex items-center gap-2">
                          {a.over_budget && (
                            <AlertTriangle
                              className="size-4 text-red-500 shrink-0"
                              aria-label={
                                a.budget
                                  ? "Projected over budget"
                                  : "Spending without budget"
                              }
                            />
                          )}
                          {a.account_name}
                        </span>
                      </td>
                      <td className="px-6 py-3 text-right">
                        <AmountInput
                          value={a.budget}
                          onSave={(amount) => saveAmount(a.account, amount)}
                        />
                      </td>
                      <td className="px-6 py-3 text-right tabular-nums">
                        {fmtAmount(a.spent)}
                      </td>
                      <td className="px-6 py-3">
                        <BudgetBar
                          percentage={a.percentage}
                          overBudget={a.over_budget}
                        />
                        <span className="text-xs text-zinc-400">
                          {a.percentage != null
                            ? `${a.percentage.toFixed(0)}%`
                            : "No budget"}
                        </span>
                      </td>
                      <td
                        className={`px-6 py-3 text-right tabular-nums ${a.over_budget ? "text-red-600 font-semibold" : ""}`}
                      >
                        {fmtAmount(a.projected)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </div>
  );
}

function AddAccount({
  accounts,
  onAdd,
}: {
  accounts: Account[];
  onAdd: (id: number) => void;
}) {
  if (accounts.length === 0) return null;
  return (
    <div className="flex justify-end mb-3">
      <select
        value=""
        onChange={(e) => e.target.value && onAdd(Number(e.target.value))}
        aria-label="Add account to budget"
        className="border border-zinc-300 rounded-md shadow-sm px-3 py-2 bg-white text-sm"
      >
        <option value="">+ Add account…</option>
        {accounts.map((a) => (
          <option key={a.id} value={a.id}>
            {a.name}
          </option>
        ))}
      </select>
    </div>
  );
}

function SummaryCard({
  label,
  value,
  status,
  highlight = false,
  children,
}: {
  label: string;
  value: number;
  status: BudgetStatus;
  highlight?: boolean;
  children?: React.ReactNode;
}) {
  return (
    <div className="bg-white p-5 rounded-lg shadow-sm">
      <p className="text-xs text-zinc-500 uppercase tracking-wide mb-2">
        {label}
      </p>
      <p
        className={`text-2xl font-bold mb-2 ${highlight ? "text-red-600" : ""}`}
      >
        {status.currency} {fmtAmount(value)}
      </p>
      {children}
    </div>
  );
}
