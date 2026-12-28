"use client";

import { Plus } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { parseApiError } from "@/_libs/api/error";
import type { Currency } from "@/_models/currency.model";
import type { Period } from "@/_models/period.model";
import type { SavingsStatus } from "@/_models/savings.model";
import type { UploadTemplate } from "@/_models/upload.model";
import { currencyService } from "@/_services/currency.service";
import { periodService } from "@/_services/period.service";
import { savingsService } from "@/_services/savings.service";
import { uploadService } from "@/_services/upload.service";
import { fmtAmount } from "@/_shared/components/Budgets";
import { MissingRates } from "@/_shared/components/MissingRates";

const periodLabel = (p: Period) =>
  `${p.year}-${String(p.month).padStart(2, "0")}`;

/** Blank means "not typed" (null) when `nullable`, e.g. the real balance before the statement arrives. */
function BalanceInput({
  value,
  onSave,
  label,
  nullable = false,
}: {
  value: number | null;
  onSave: (amount: number | null) => void;
  label: string;
  nullable?: boolean;
}) {
  const shown = value === null ? "" : value.toFixed(2);
  const [text, setText] = useState(shown);
  useEffect(() => setText(shown), [shown]);

  const commit = () => {
    if (text.trim() === "") {
      if (nullable && value !== null) onSave(null);
      else setText(shown);
      return;
    }
    const amount = Number(text);
    if (Number.isNaN(amount)) {
      setText(shown); // ponytail: invalid input just reverts
      return;
    }
    if (amount !== value) onSave(amount);
  };

  return (
    <input
      type="number"
      step="0.01"
      value={text}
      onChange={(e) => setText(e.target.value)}
      onBlur={commit}
      onKeyDown={(e) => e.key === "Enter" && e.currentTarget.blur()}
      placeholder={nullable ? "—" : undefined}
      aria-label={label}
      className="w-36 border border-zinc-300 rounded-md px-2 py-1 text-right text-sm bg-white"
    />
  );
}

export default function Savings() {
  const [periods, setPeriods] = useState<Period[]>([]);
  const [periodId, setPeriodId] = useState<number | null>(null);
  const [status, setStatus] = useState<SavingsStatus | null>(null);
  const [templates, setTemplates] = useState<UploadTemplate[]>([]);
  const [currencies, setCurrencies] = useState<Currency[]>([]);
  const [name, setName] = useState("");
  const [currency, setCurrency] = useState<number | "">("");
  const [template, setTemplate] = useState<number | null>(null);

  useEffect(() => {
    uploadService
      .getTemplates(true)
      .then((all) =>
        setTemplates(all.filter((t) => t.upload_type === "SAVINGS_ACCOUNT")),
      );
    currencyService.getAll().then(setCurrencies);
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
    });
  }, []);

  const load = useCallback(async (id: number) => {
    setStatus(await savingsService.getStatus(id));
  }, []);

  useEffect(() => {
    if (periodId !== null) load(periodId);
  }, [periodId, load]);

  async function save(
    account: number,
    field: "opening" | "real",
    value: number | null,
  ) {
    if (periodId === null) return;
    try {
      setStatus(
        await savingsService.setBalance(account, periodId, field, value),
      );
    } catch (err) {
      toast.error(parseApiError(err) ?? "Could not save the balance");
    }
  }

  async function changeTemplate(account: number, value: number | null) {
    if (periodId === null) return;
    try {
      await savingsService.setTemplate(account, value);
      await load(periodId);
    } catch (err) {
      toast.error(parseApiError(err) ?? "Could not save the template");
    }
  }

  async function addAccount(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim() || currency === "" || periodId === null) return;
    try {
      await savingsService.create(name.trim(), currency, template);
      setName("");
      setTemplate(null);
      await load(periodId);
    } catch (err) {
      toast.error(parseApiError(err) ?? "Could not create the account");
    }
  }

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <div className="flex flex-wrap justify-between items-center gap-4 mb-6">
        <h1 className="text-3xl font-bold">Savings</h1>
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
      </div>

      {!periods.length ? (
        <p className="text-sm text-zinc-500">Create a period first.</p>
      ) : !status ? (
        <div className="py-6 text-zinc-500">Loading...</div>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
            <div className="bg-white p-5 rounded-lg shadow-sm">
              <p className="text-xs text-zinc-500 uppercase tracking-wide mb-2">
                Cash
              </p>
              <p className="text-2xl font-bold">
                {status.local_currency} {fmtAmount(status.total)}
              </p>
              <p className="text-xs text-zinc-400 mt-1">
                Real balance where typed, else the calculated one.
              </p>
            </div>
            <div className="bg-white p-5 rounded-lg shadow-sm">
              <p className="text-xs text-zinc-500 uppercase tracking-wide mb-2">
                Calculated
              </p>
              <p className="text-2xl font-bold">
                {status.local_currency} {fmtAmount(status.total_calculated)}
              </p>
              <p className="text-xs text-zinc-400 mt-1">
                Opening + movements of the uploads with the account template, at
                the latest exchange rate.
              </p>
            </div>
          </div>
          <MissingRates codes={status.missing_rates} />

          {status.accounts.length > 0 && (
            <div className="bg-white rounded-lg shadow overflow-x-auto mb-6">
              <table className="w-full">
                <thead className="bg-zinc-100 border-b">
                  <tr>
                    <th className="text-left px-6 py-3 font-semibold">
                      Account
                    </th>
                    <th className="text-right px-6 py-3 font-semibold">
                      Opening
                    </th>
                    <th className="text-left px-6 py-3 font-semibold">
                      Template
                    </th>
                    <th className="text-right px-6 py-3 font-semibold">
                      Movements
                    </th>
                    <th className="text-right px-6 py-3 font-semibold">
                      Calculated
                    </th>
                    <th className="text-right px-6 py-3 font-semibold">Real</th>
                    <th className="text-right px-6 py-3 font-semibold">
                      Difference
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {status.accounts.map((a) => (
                    <tr key={a.account} className="border-b hover:bg-zinc-50">
                      <td className="px-6 py-3">
                        {a.account_name}{" "}
                        <span className="text-xs text-zinc-400">
                          {a.currency}
                        </span>
                      </td>
                      <td className="px-6 py-3 text-right">
                        <BalanceInput
                          value={a.opening}
                          label="Opening balance"
                          onSave={(v) => save(a.account, "opening", v)}
                        />
                      </td>
                      <td className="px-6 py-3">
                        <TemplateSelect
                          templates={templates}
                          value={a.template}
                          onChange={(v) => changeTemplate(a.account, v)}
                        />
                      </td>
                      <td className="px-6 py-3 text-right tabular-nums">
                        {fmtAmount(a.movements)}
                      </td>
                      <td className="px-6 py-3 text-right tabular-nums">
                        {fmtAmount(a.calculated)}
                      </td>
                      <td className="px-6 py-3 text-right">
                        <BalanceInput
                          value={a.real}
                          label="Real balance"
                          nullable
                          onSave={(v) => save(a.account, "real", v)}
                        />
                      </td>
                      <td
                        className={`px-6 py-3 text-right tabular-nums ${a.difference ? "text-amber-600 font-semibold" : "text-zinc-400"}`}
                      >
                        {a.difference === null ? "—" : fmtAmount(a.difference)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <form
            onSubmit={addAccount}
            className="flex flex-wrap gap-3 items-center"
          >
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="New savings account"
              aria-label="Account name"
              className="border border-zinc-300 rounded-md px-3 py-2 bg-white text-sm"
            />
            <select
              value={currency}
              onChange={(e) =>
                setCurrency(e.target.value ? Number(e.target.value) : "")
              }
              aria-label="Currency"
              className="border border-zinc-300 rounded-md px-3 py-2 bg-white text-sm"
            >
              <option value="">Currency…</option>
              {currencies.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.alpha3}
                </option>
              ))}
            </select>
            <TemplateSelect
              templates={templates}
              value={template}
              onChange={setTemplate}
            />
            <button
              type="submit"
              disabled={!name.trim() || currency === ""}
              className="flex items-center gap-2 px-4 py-2 bg-zinc-900 text-white rounded-lg hover:bg-zinc-800 transition-colors disabled:opacity-50"
            >
              <Plus className="size-5" /> Add
            </button>
          </form>
        </>
      )}
    </div>
  );
}

function TemplateSelect({
  templates,
  value,
  onChange,
}: {
  templates: UploadTemplate[];
  value: number | null;
  onChange: (value: number | null) => void;
}) {
  return (
    <select
      value={value ?? ""}
      onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}
      aria-label="Upload template"
      className="border border-zinc-300 rounded-md px-2 py-1.5 bg-white text-sm"
    >
      <option value="">No template</option>
      {templates.map((t) => (
        <option key={t.id} value={t.id}>
          {t.name}
        </option>
      ))}
    </select>
  );
}
