"use client";

import { Plus, Split, Trash2 } from "lucide-react";
import { useState } from "react";
import { useT } from "@/_libs/i18n";
import { notifyError } from "@/_libs/notify";
import type { Account } from "@/_models/account.model";
import type { Transaction } from "@/_models/transaction.model";
import { useTransactionStore } from "@/_store/transaction.store";

interface SplitFormProps {
  transaction: Transaction;
  accounts: Account[];
  onDone: () => void;
}

type Part = { account: string; amount: string };

const cents = (n: number) => Math.round(n * 100);

export default function SplitForm({
  transaction,
  accounts,
  onDone,
}: SplitFormProps) {
  const t = useT();
  const split = useTransactionStore((s) => s.split);
  const total = transaction.amount.value;
  const [parts, setParts] = useState<Part[]>([
    { account: String(transaction.account.id), amount: String(total) },
    { account: "", amount: "0" },
  ]);
  const [saving, setSaving] = useState(false);

  const remaining =
    (cents(total) -
      parts.reduce((sum, p) => sum + cents(Number(p.amount) || 0), 0)) /
    100;
  const ready = remaining === 0 && parts.every((p) => p.account);

  const update = (i: number, change: Partial<Part>) =>
    setParts(parts.map((p, j) => (j === i ? { ...p, ...change } : p)));

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await split(
        transaction.id,
        parts.map((p) => ({
          account: Number(p.account),
          amount: Number(p.amount),
        })),
      );
      onDone();
    } catch (error) {
      notifyError(t("split.failed"), error);
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={onSubmit} className="space-y-3">
      <p className="text-sm text-zinc-600">
        {transaction.description} · {total} {transaction.amount.currency}
      </p>
      {parts.map((part, i) => (
        <div key={i} className="flex gap-2">
          <select
            aria-label={`${t("split.account")} ${i + 1}`}
            value={part.account}
            onChange={(e) => update(i, { account: e.target.value })}
            className="block w-full border border-zinc-300 rounded-md shadow-sm p-2 bg-white"
          >
            <option value="">{t("split.selectAccount")}</option>
            {accounts.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </select>
          <input
            aria-label={`${t("split.amount")} ${i + 1}`}
            type="number"
            step="0.01"
            value={part.amount}
            onChange={(e) => update(i, { amount: e.target.value })}
            className="block w-32 border border-zinc-300 rounded-md shadow-sm p-2"
          />
          <button
            type="button"
            aria-label={t("tip.removePart")}
            title={t("tip.removePart")}
            onClick={() => setParts(parts.filter((_, j) => j !== i))}
            disabled={parts.length <= 2}
            className="min-w-6 px-2 text-zinc-600 hover:text-red-600 disabled:opacity-30"
          >
            <Trash2 className="size-4" aria-hidden />
          </button>
        </div>
      ))}
      <button
        type="button"
        onClick={() =>
          setParts([...parts, { account: "", amount: String(remaining) }])
        }
        className="text-sm text-blue-600 hover:underline flex items-center gap-1"
      >
        <Plus className="size-4" aria-hidden /> {t("split.addPart")}
      </button>
      <p
        className={`text-sm ${remaining === 0 ? "text-green-700" : "text-red-600"}`}
      >
        {t("split.remaining")}: {remaining} {transaction.amount.currency}
      </p>
      <div className="flex gap-2">
        <button
          type="submit"
          disabled={!ready || saving}
          className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors flex items-center gap-2 disabled:opacity-50"
        >
          <Split className="size-4" aria-hidden />
          {t("split.submit")}
        </button>
        <button
          type="button"
          onClick={onDone}
          className="px-4 py-2 bg-zinc-200 text-zinc-700 rounded-md hover:bg-zinc-300 transition-colors"
        >
          {t("common.cancel")}
        </button>
      </div>
    </form>
  );
}
