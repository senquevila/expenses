"use client";

import { ArrowDown, ArrowUp, RefreshCw, Sparkles } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { parseApiError } from "@/_libs/api/error";
import type { Budget, BudgetStatus } from "@/_models/budget.model";
import type { Period } from "@/_models/period.model";
import { budgetService } from "@/_services/budget.service";
import { periodService } from "@/_services/period.service";

export const fmtAmount = (v: number) =>
  v.toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

const compact = new Intl.NumberFormat(undefined, {
  notation: "compact",
  maximumFractionDigits: 1,
});
// 1548 -> "1.5K"; under 1000 rounds to the nearest quarter of a hundred: 342.86 -> "350"
const fmtShort = (v: number) =>
  Math.abs(v) >= 1000
    ? compact.format(v)
    : (Math.round(v / 25) * 25).toLocaleString();

type AccountLine = BudgetStatus["accounts"][number];

// each column sorts by the value it shows; "Used" with no budget sorts as the most used
const COLUMNS: {
  label: string;
  value: (a: AccountLine) => string | number;
  className: string;
}[] = [
  { label: "Account", value: (a) => a.account_name, className: "text-left" },
  { label: "Budgeted", value: (a) => a.budget, className: "text-right" },
  { label: "Spent", value: (a) => a.spent, className: "text-right" },
  {
    label: "Used",
    value: (a) => a.percentage ?? Number.POSITIVE_INFINITY,
    className: "text-left w-48",
  },
  { label: "Projected", value: (a) => a.projected, className: "text-right" },
  {
    label: "Status",
    value: (a) => a.spent - a.budget,
    className: "text-right",
  },
];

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

export default function Budgets() {
  const [periods, setPeriods] = useState<Period[]>([]);
  const [periodId, setPeriodId] = useState<number | null>(null);
  const [budget, setBudget] = useState<Budget | null>(null);
  const [status, setStatus] = useState<BudgetStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  // default matches the API order: most spent first
  const [sort, setSort] = useState({ col: 2, desc: true });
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

  const column = COLUMNS[sort.col];
  const sortedAccounts = [...(status?.accounts ?? [])].sort((x, y) => {
    const a = column.value(x);
    const b = column.value(y);
    const r =
      typeof a === "string"
        ? a.localeCompare(String(b))
        : Math.sign(a - Number(b)) || 0; // || 0: Infinity - Infinity is NaN
    return sort.desc ? -r : r;
  });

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
            <SummaryCard
              label="Budgeted"
              value={status.budget}
              status={status}
            />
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

          {status.accounts.length === 0 ? (
            <p className="text-sm text-zinc-500">
              No expense accounts had spending in the last 3 closed periods.
            </p>
          ) : (
            <div className="bg-white rounded-lg shadow overflow-x-auto">
              <table className="w-full">
                <thead className="bg-zinc-100 border-b">
                  <tr>
                    {COLUMNS.map((c, i) => {
                      const active = sort.col === i;
                      const Arrow = sort.desc ? ArrowDown : ArrowUp;
                      return (
                        <th
                          key={c.label}
                          aria-sort={
                            active
                              ? sort.desc
                                ? "descending"
                                : "ascending"
                              : "none"
                          }
                          className={`px-6 py-3 font-semibold ${c.className}`}
                        >
                          <button
                            type="button"
                            onClick={() =>
                              setSort({
                                col: i,
                                // a new column starts A→Z for names, biggest first for numbers
                                desc: active ? !sort.desc : i !== 0,
                              })
                            }
                            className="inline-flex items-center gap-1 font-semibold hover:text-zinc-900"
                          >
                            {c.label}
                            {active && <Arrow className="size-4" aria-hidden />}
                          </button>
                        </th>
                      );
                    })}
                  </tr>
                </thead>
                <tbody>
                  {sortedAccounts.map((a) => (
                    <tr key={a.account} className="border-b hover:bg-zinc-50">
                      <td className="px-6 py-3">{a.account_name}</td>
                      <td className="px-6 py-3 text-right tabular-nums">
                        {fmtAmount(a.budget)}
                      </td>
                      <td className="px-6 py-3 text-right tabular-nums">
                        {fmtAmount(a.spent)}
                      </td>
                      <td className="px-6 py-3">
                        {/* past 99% a full bar says nothing the number doesn't */}
                        {a.percentage != null && a.percentage <= 99 && (
                          <BudgetBar
                            percentage={a.percentage}
                            overBudget={a.over_budget}
                          />
                        )}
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
                      <td
                        className={`px-6 py-3 text-right tabular-nums font-semibold ${a.spent > a.budget ? "text-red-600" : "text-emerald-600"}`}
                      >
                        {!a.budget && !a.spent
                          ? "—"
                          : a.spent > a.budget
                            ? `+${fmtShort(a.spent - a.budget)} over`
                            : `${fmtShort(a.budget - a.spent)} left`}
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
