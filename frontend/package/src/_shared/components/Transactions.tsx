"use client";

import * as Dialog from "@radix-ui/react-dialog";
import {
  ChevronDown,
  ChevronRight,
  FileText,
  Pencil,
  Plus,
  Search,
  Split,
} from "lucide-react";
import Papa from "papaparse";
import { Fragment, useEffect, useState } from "react";
import { useT } from "@/_libs/i18n";
import { notifyError } from "@/_libs/notify";
import type { Transaction } from "@/_models/transaction.model";
import { uploadService } from "@/_services/upload.service";
import Money from "@/_shared/components/Money";
import Pagination from "@/_shared/components/Pagination";
import SplitForm from "@/_shared/components/SplitForm";
import TransactionForm from "@/_shared/components/TransactionForm";
import { useAccountStore } from "@/_store/account.store";
import { useTransactionStore } from "@/_store/transaction.store";

const DEBOUNCE_DELAY_MS = 400;

interface TransactionsProps {
  initialPeriod?: number;
  initialAccount?: number;
}

export default function Transactions({
  initialPeriod,
  initialAccount,
}: TransactionsProps) {
  const t = useT();
  const transactions = useTransactionStore((s) => s.transactions);
  const total = useTransactionStore((s) => s.total);
  const loading = useTransactionStore((s) => s.loading);
  const fetchAll = useTransactionStore((s) => s.fetchAll);
  const page = useTransactionStore((s) => s.page);
  const totalCount = useTransactionStore((s) => s.totalCount);
  const totalPages = useTransactionStore((s) => s.totalPages);
  const [open, setOpen] = useState(false);
  const [editingTransaction, setEditingTransaction] =
    useState<Transaction | null>(null);
  const [splitting, setSplitting] = useState<Transaction | null>(null);
  const [expanded, setExpanded] = useState<Set<number>>(new Set());
  const [csv, setCsv] = useState<{ name: string; rows: string[][] } | null>(
    null,
  );
  const accounts = useAccountStore((s) => s.accounts);
  const fetchAccounts = useAccountStore((s) => s.fetchAll);
  const [selectedAccount, setSelectedAccount] = useState<number | "">(
    initialAccount ?? "",
  );
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");

  useEffect(() => {
    const timer = setTimeout(
      () => setDebouncedSearch(searchQuery),
      DEBOUNCE_DELAY_MS,
    );
    return () => clearTimeout(timer);
  }, [searchQuery]);

  useEffect(() => {
    fetchAccounts();
  }, [fetchAccounts]);

  // end date defaults to the last day of the start date's month; user can still change it
  function handleDateFromChange(value: string) {
    setDateFrom(value);
    if (!value) return;
    const [y, m] = value.split("-").map(Number);
    const lastDay = new Date(y, m, 0).getDate();
    setDateTo(`${value.slice(0, 7)}-${lastDay}`);
  }

  const filterParams = {
    period: initialPeriod,
    account: selectedAccount || undefined,
    description: debouncedSearch || undefined,
    date_from: dateFrom || undefined,
    date_to: dateTo || undefined,
  };

  // biome-ignore lint/correctness/useExhaustiveDependencies: filterParams is rebuilt every render; depend on its inputs instead
  useEffect(() => {
    fetchAll(filterParams);
  }, [
    fetchAll,
    initialPeriod,
    selectedAccount,
    debouncedSearch,
    dateFrom,
    dateTo,
  ]);

  async function openUploadFile(uploadId: number) {
    try {
      const file = await uploadService.getFile(
        await uploadService.getById(uploadId),
      );
      const { data } = Papa.parse<string[]>(await file.text(), {
        skipEmptyLines: true,
      });
      setCsv({ name: file.name, rows: data });
    } catch (e) {
      notifyError("Failed to open upload file", e);
    }
  }

  function toggle(id: number) {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (!next.delete(id)) next.add(id);
      return next;
    });
  }

  // a split parent shows its parts on demand; parts sit indented right below it
  function renderRow(
    transaction: Transaction,
    parts: Transaction[],
    isOpen: boolean,
    isPart = false,
  ) {
    return (
      <tr
        key={transaction.id}
        id={`tx-${transaction.id}`}
        className={`border-b hover:bg-zinc-50 ${isPart ? "bg-zinc-50 text-sm" : ""}`}
      >
        <td className="px-6 py-4">{transaction.payment_date}</td>
        <td className={`py-4 pr-6 ${isPart ? "pl-12" : "pl-6"}`}>
          {parts.length > 0 ? (
            <button
              type="button"
              onClick={() => toggle(transaction.id)}
              aria-expanded={isOpen}
              aria-controls={parts.map((p) => `tx-${p.id}`).join(" ")}
              title={t(isOpen ? "tip.hideParts" : "tip.showParts")}
              className="flex items-center gap-2 text-left rounded hover:underline"
            >
              {isOpen ? (
                <ChevronDown className="size-4 shrink-0" aria-hidden />
              ) : (
                <ChevronRight className="size-4 shrink-0" aria-hidden />
              )}
              <span>{transaction.description}</span>
              <span className="shrink-0 px-2 py-0.5 rounded bg-zinc-200 text-xs text-zinc-700">
                {parts.length} {t("split.parts")}
              </span>
            </button>
          ) : (
            transaction.description
          )}
        </td>
        <td className="px-6 py-4">{transaction.account.name}</td>
        <td className="px-6 py-4 text-right">
          <Money value={transaction.amount} />
        </td>
        <td className="px-6 py-4 text-right whitespace-nowrap">
          {transaction.upload !== null && (
            <button
              type="button"
              onClick={() =>
                transaction.upload !== null &&
                openUploadFile(transaction.upload)
              }
              className="p-1.5 rounded hover:bg-zinc-100 transition-colors"
              aria-label={t("tip.viewCsv")}
              title={t("tip.viewCsv")}
            >
              <FileText className="size-4 text-zinc-600" aria-hidden />
            </button>
          )}
          {parts.length === 0 && (
            <button
              type="button"
              onClick={() => setSplitting(transaction)}
              className="p-1.5 rounded hover:bg-zinc-100 transition-colors"
              aria-label={t("tip.split")}
              title={t("tip.split")}
            >
              <Split className="size-4 text-zinc-600" aria-hidden />
            </button>
          )}
          <button
            type="button"
            onClick={() => setEditingTransaction(transaction)}
            className="p-1.5 rounded hover:bg-zinc-100 transition-colors"
            aria-label={t("tip.editTransaction")}
            title={t("tip.editTransaction")}
          >
            <Pencil className="size-4 text-zinc-600" aria-hidden />
          </button>
        </td>
      </tr>
    );
  }

  function goToPage(p: number) {
    fetchAll({ ...filterParams, page: p });
  }

  if (loading)
    return (
      <div className="p-8" role="status">
        {t("common.loading")}
      </div>
    );

  return (
    <div className="p-8">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold">{t("nav.transactions")}</h1>
        <div className="flex items-center gap-3">
          <div className="relative">
            <Search
              className="absolute left-3 top-1/2 -translate-y-1/2 size-4 text-zinc-400 pointer-events-none"
              aria-hidden
            />
            <input
              type="text"
              placeholder={t("tx.search")}
              aria-label={t("tx.searchLabel")}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-9 pr-3 py-2 border border-zinc-300 rounded-md shadow-sm bg-white text-sm w-52"
            />
          </div>
          <input
            type="date"
            aria-label={t("tip.fromDate")}
            title={t("tip.fromDate")}
            value={dateFrom}
            max={dateTo || undefined}
            onChange={(e) => handleDateFromChange(e.target.value)}
            className="border border-zinc-300 rounded-md shadow-sm px-3 py-2 bg-white text-sm"
          />
          <input
            type="date"
            aria-label={t("tip.toDate")}
            title={t("tip.toDate")}
            value={dateTo}
            min={dateFrom || undefined}
            onChange={(e) => setDateTo(e.target.value)}
            className="border border-zinc-300 rounded-md shadow-sm px-3 py-2 bg-white text-sm"
          />
          <select
            aria-label={t("tx.filterAccount")}
            value={selectedAccount}
            onChange={(e) =>
              setSelectedAccount(
                e.target.value === "" ? "" : Number(e.target.value),
              )
            }
            className="border border-zinc-300 rounded-md shadow-sm px-3 py-2 bg-white text-sm"
          >
            <option value="">{t("tx.allAccounts")}</option>
            {accounts.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </select>
          <Dialog.Root open={open} onOpenChange={setOpen}>
            <Dialog.Trigger asChild>
              <button
                type="button"
                className="flex items-center gap-2 px-4 py-2 bg-zinc-900 text-white rounded-lg hover:bg-zinc-800 transition-colors"
              >
                <Plus className="size-5" aria-hidden />
                {t("tx.add")}
              </button>
            </Dialog.Trigger>
            <Dialog.Portal>
              <Dialog.Overlay className="fixed inset-0 bg-black/40 z-40" />
              <Dialog.Content
                aria-describedby={undefined}
                className="fixed left-1/2 top-1/2 z-50 w-full max-w-md -translate-x-1/2 -translate-y-1/2 rounded-lg bg-white p-6 shadow-lg"
              >
                <Dialog.Title className="text-xl font-semibold mb-4">
                  {t("tx.new")}
                </Dialog.Title>
                <TransactionForm onCancel={() => setOpen(false)} />
              </Dialog.Content>
            </Dialog.Portal>
          </Dialog.Root>
        </div>
      </div>

      <Dialog.Root
        open={!!editingTransaction}
        onOpenChange={(o) => !o && setEditingTransaction(null)}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 bg-black/40 z-40" />
          <Dialog.Content
            aria-describedby={undefined}
            className="fixed left-1/2 top-1/2 z-50 w-full max-w-md -translate-x-1/2 -translate-y-1/2 rounded-lg bg-white p-6 shadow-lg"
          >
            <Dialog.Title className="text-xl font-semibold mb-4">
              {t("tip.editTransaction")}
            </Dialog.Title>
            {editingTransaction && (
              <TransactionForm
                transaction={editingTransaction}
                onCancel={() => setEditingTransaction(null)}
              />
            )}
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>

      <Dialog.Root
        open={!!splitting}
        onOpenChange={(o) => !o && setSplitting(null)}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 bg-black/40 z-40" />
          <Dialog.Content
            aria-describedby={undefined}
            className="fixed left-1/2 top-1/2 z-50 w-full max-w-lg -translate-x-1/2 -translate-y-1/2 rounded-lg bg-white p-6 shadow-lg"
          >
            <Dialog.Title className="text-xl font-semibold mb-4">
              {t("split.title")}
            </Dialog.Title>
            {splitting && (
              <SplitForm
                transaction={splitting}
                accounts={accounts}
                onDone={() => setSplitting(null)}
              />
            )}
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>

      <Dialog.Root open={!!csv} onOpenChange={(o) => !o && setCsv(null)}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 bg-black/40 z-40" />
          <Dialog.Content
            aria-describedby={undefined}
            className="fixed left-1/2 top-1/2 z-50 w-[95vw] max-w-6xl max-h-[90vh] flex flex-col -translate-x-1/2 -translate-y-1/2 rounded-lg bg-white p-6 shadow-lg"
          >
            <Dialog.Title className="text-xl font-semibold mb-4">
              {csv?.name}
            </Dialog.Title>
            <div className="overflow-auto border rounded">
              <table className="text-xs">
                <tbody>
                  {csv?.rows.map((row, i) => (
                    <tr key={i} className={i === 0 ? "" : "even:bg-zinc-50"}>
                      {row.map((cell, j) => {
                        const Cell = i === 0 ? "th" : "td";
                        return (
                          <Cell
                            key={j}
                            scope={i === 0 ? "col" : undefined}
                            className={`border px-2 py-1 whitespace-nowrap text-left ${
                              i === 0 ? "bg-zinc-100 sticky top-0" : ""
                            }`}
                          >
                            {cell}
                          </Cell>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>

      <div className="bg-white rounded-lg shadow overflow-hidden">
        <table className="w-full">
          <thead className="bg-zinc-100 border-b">
            <tr>
              <th scope="col" className="text-left px-6 py-3 font-semibold">
                {t("tx.date")}
              </th>
              <th scope="col" className="text-left px-6 py-3 font-semibold">
                {t("tx.description")}
              </th>
              <th scope="col" className="text-left px-6 py-3 font-semibold">
                {t("tx.account")}
              </th>
              <th scope="col" className="text-right px-6 py-3 font-semibold">
                {t("tx.amount")}
              </th>
              <th scope="col" className="px-6 py-3">
                <span className="sr-only">{t("tx.actions")}</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {transactions.map((transaction) => {
              const parts = transaction.children ?? [];
              const isOpen = expanded.has(transaction.id);
              return (
                <Fragment key={transaction.id}>
                  {renderRow(transaction, parts, isOpen)}
                  {isOpen &&
                    parts.map((part) => renderRow(part, [], false, true))}
                </Fragment>
              );
            })}
          </tbody>
          {total && (
            <tfoot className="bg-zinc-50 border-t font-semibold">
              <tr>
                <td className="px-6 py-3" colSpan={3}>
                  {t("tx.total")} ({totalCount} {t("tx.countLabel")})
                </td>
                <td className="px-6 py-3 text-right">
                  <Money value={total} />
                </td>
                <td />
              </tr>
            </tfoot>
          )}
        </table>
      </div>
      <Pagination
        page={page}
        totalPages={totalPages}
        loading={loading}
        onPageChange={goToPage}
        count={totalCount}
        itemLabel="transaction"
      />
    </div>
  );
}
