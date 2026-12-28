"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import * as AlertDialog from "@radix-ui/react-alert-dialog";
import * as Dialog from "@radix-ui/react-dialog";
import { Link2, Plus } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { parseApiError } from "@/_libs/api/error";
import type { Currency } from "@/_models/currency.model";
import {
  CreateTransactionRequestSchema,
  type Transaction,
} from "@/_models/transaction.model";
import { currencyService } from "@/_services/currency.service";
import AssociationForm from "@/_shared/components/AssociationForm";
import { useAccountStore } from "@/_store/account.store";
import { usePeriodStore } from "@/_store/period.store";
import { useTransactionStore } from "@/_store/transaction.store";

interface TransactionFormProps {
  onCancel?: () => void;
  transaction?: Transaction;
}

type FormValues = {
  period: number;
  account: number;
  payment_date: string;
  description: string | null;
  amount: number;
  currency: number;
};

const today = new Date().toISOString().split("T")[0];

function getDefaultValues(transaction?: Transaction): Partial<FormValues> {
  if (transaction) {
    return {
      payment_date: transaction.payment_date,
      amount: transaction.amount.value,
      currency: 0, // resolved after currencies load
      description: transaction.description ?? "",
      period: transaction.period.id,
      account: transaction.account.id,
    };
  }

  return {
    payment_date: today,
    amount: 0,
    currency: 0, // resolved after currencies load
    description: "",
  };
}

function buildTransactionPayload(data: FormValues): FormValues {
  if (typeof data.period !== "number" || Number.isNaN(data.period)) {
    throw new Error("Please select a valid period.");
  }
  if (typeof data.account !== "number" || Number.isNaN(data.account)) {
    throw new Error("Please select a valid account.");
  }

  return {
    period: data.period,
    account: data.account,
    payment_date: data.payment_date,
    description: data.description,
    amount: data.amount,
    currency: data.currency,
  };
}

export default function TransactionForm({
  onCancel,
  transaction,
}: TransactionFormProps) {
  const add = useTransactionStore((s) => s.add);
  const edit = useTransactionStore((s) => s.edit);
  const periods = usePeriodStore((s) => s.periods);
  const fetchPeriods = usePeriodStore((s) => s.fetchAll);
  const accounts = useAccountStore((s) => s.accounts);
  const fetchAccounts = useAccountStore((s) => s.fetchAll);
  // store is alphabetical; unranked (new) accounts keep that order at the end
  const accountsByUsage = useMemo(
    () =>
      [...accounts].sort(
        (a, b) =>
          (a.usage_position ?? Infinity) - (b.usage_position ?? Infinity),
      ),
    [accounts],
  );
  const [currencies, setCurrencies] = useState<Currency[]>([]);
  const [loadingCurrencies, setLoadingCurrencies] = useState(true);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [associateToken, setAssociateToken] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    setValue,
    getValues,
    reset,
    watch,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(CreateTransactionRequestSchema),
    defaultValues: getDefaultValues(transaction),
  });

  useEffect(() => {
    reset(getDefaultValues(transaction));
  }, [transaction, reset]);

  useEffect(() => {
    fetchPeriods();
    fetchAccounts();
  }, [fetchPeriods, fetchAccounts]);

  useEffect(() => {
    if (transaction) return;
    if (periods.length === 0) return;
    const lastPeriod = periods.reduce((a, b) =>
      a.year * 12 + a.month >= b.year * 12 + b.month ? a : b,
    );
    if (!getValues("period")) {
      setValue("period", lastPeriod.id);
    }
  }, [transaction, periods, getValues, setValue]);

  useEffect(() => {
    let isMounted = true;

    const loadCurrencies = async () => {
      setLoadingCurrencies(true);
      try {
        const data = await currencyService.getAll();
        if (!isMounted) return;
        setCurrencies(data);
      } catch (error) {
        console.error("Failed to fetch currencies:", error);
      } finally {
        if (isMounted) setLoadingCurrencies(false);
      }
    };

    loadCurrencies();

    return () => {
      isMounted = false;
    };
  }, []);

  useEffect(() => {
    if (currencies.length === 0) return;
    if (getValues("currency")) return;
    const match = transaction
      ? currencies.find((c) => c.alpha3 === transaction.amount.currency)
      : null;
    setValue("currency", match?.id ?? currencies[0].id);
  }, [currencies, transaction, getValues, setValue]);

  const onSubmit = async (data: FormValues) => {
    try {
      const payload = buildTransactionPayload(data);
      if (transaction) {
        await edit(transaction.id, payload);
      } else {
        await add(payload);
      }
      onCancel?.();
    } catch (error: unknown) {
      console.error("Failed to save transaction:", error);
      const details = parseApiError(error);
      const prefix = transaction
        ? "Failed to update transaction."
        : "Failed to create transaction.";
      setSubmitError(
        `${prefix}${details ? ` ${details}` : " Please try again."}`,
      );
    }
  };

  return (
    <>
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div>
          <label
            htmlFor="period"
            className="block text-sm font-medium text-zinc-700"
          >
            Period
          </label>
          <select
            id="period"
            {...register("period", { valueAsNumber: true })}
            value={watch("period") || ""}
            className="mt-1 block w-full border border-zinc-300 rounded-md shadow-sm p-2 bg-white"
            disabled={periods.length === 0 || !!transaction}
          >
            <option value="">Select period</option>
            {periods.map((period) => (
              <option key={period.id} value={period.id}>
                {period.year}-{String(period.month).padStart(2, "0")}
              </option>
            ))}
          </select>
          {errors.period && (
            <p className="text-red-500 text-sm mt-1">{errors.period.message}</p>
          )}
        </div>
        <div>
          <label
            htmlFor="account"
            className="block text-sm font-medium text-zinc-700"
          >
            Account
          </label>
          <select
            id="account"
            {...register("account", { valueAsNumber: true })}
            value={watch("account") || ""}
            className="mt-1 block w-full border border-zinc-300 rounded-md shadow-sm p-2 bg-white"
            disabled={accounts.length === 0}
          >
            <option value="">Select account</option>
            {accountsByUsage.map((account) => (
              <option key={account.id} value={account.id}>
                {account.name}
              </option>
            ))}
          </select>
          {errors.account && (
            <p className="text-red-500 text-sm mt-1">
              {errors.account.message}
            </p>
          )}
        </div>
        <div>
          <label
            htmlFor="payment_date"
            className="block text-sm font-medium text-zinc-700"
          >
            Date
          </label>
          <input
            id="payment_date"
            type="date"
            {...register("payment_date")}
            disabled={!!transaction}
            className="mt-1 block w-full border border-zinc-300 rounded-md shadow-sm p-2 disabled:bg-zinc-100 disabled:cursor-not-allowed"
          />
          {errors.payment_date && (
            <p className="text-red-500 text-sm mt-1">
              {errors.payment_date.message}
            </p>
          )}
        </div>
        <div>
          <label
            htmlFor="description"
            className="block text-sm font-medium text-zinc-700"
          >
            Description
          </label>
          <input
            id="description"
            type="text"
            {...register("description")}
            className="mt-1 block w-full border border-zinc-300 rounded-md shadow-sm p-2"
          />
          {errors.description && (
            <p className="text-red-500 text-sm mt-1">
              {errors.description.message}
            </p>
          )}
        </div>
        <div>
          <label
            htmlFor="amount"
            className="block text-sm font-medium text-zinc-700"
          >
            Amount
          </label>
          <div className="flex gap-2">
            <input
              id="amount"
              type="number"
              step="0.01"
              {...register("amount", { valueAsNumber: true })}
              placeholder="Value"
              disabled={!!transaction}
              className="mt-1 block w-full border border-zinc-300 rounded-md shadow-sm p-2 disabled:bg-zinc-100 disabled:cursor-not-allowed"
            />
            <select
              {...register("currency", { valueAsNumber: true })}
              value={watch("currency") ?? ""}
              className="mt-1 block w-48 border border-zinc-300 rounded-md shadow-sm p-2 bg-white"
              disabled={
                loadingCurrencies || currencies.length === 0 || !!transaction
              }
            >
              <option value="">Currency</option>
              {currencies.map((currency) => (
                <option key={currency.id} value={currency.id}>
                  {currency.alpha3}
                </option>
              ))}
            </select>
          </div>
          {errors.amount && (
            <p className="text-red-500 text-sm mt-1">{errors.amount.message}</p>
          )}
          {errors.currency && (
            <p className="text-red-500 text-sm mt-1">
              {errors.currency.message}
            </p>
          )}
        </div>
        <div className="flex gap-2">
          <button
            type="submit"
            className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors"
          >
            <Plus className="size-5 inline-block mr-2" />
            {transaction ? "Save Changes" : "Add Transaction"}
          </button>
          <button
            type="button"
            onClick={() => onCancel?.()}
            className="px-4 py-2 bg-zinc-200 text-zinc-700 rounded-md hover:bg-zinc-300 transition-colors"
          >
            Cancel
          </button>
          {transaction && (
            <button
              type="button"
              onClick={() => setAssociateToken(getValues("description") ?? "")}
              disabled={!watch("description")}
              className="ml-auto px-4 py-2 bg-zinc-900 text-white rounded-md hover:bg-zinc-800 transition-colors flex items-center gap-2 disabled:opacity-50"
            >
              <Link2 className="size-4" />
              Associate
            </button>
          )}
        </div>
      </form>

      {/* outside the <form>: React events bubble through portals and would submit it */}
      <Dialog.Root
        open={associateToken !== null}
        onOpenChange={(open) => !open && setAssociateToken(null)}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 bg-black/40 z-[60]" />
          <Dialog.Content className="fixed left-1/2 top-1/2 z-[70] w-full max-w-md -translate-x-1/2 -translate-y-1/2 rounded-lg bg-white p-6 shadow-lg">
            <Dialog.Title className="text-xl font-semibold mb-4">
              New Association
            </Dialog.Title>
            {associateToken !== null && (
              <AssociationForm
                token={associateToken}
                onCancel={() => setAssociateToken(null)}
              />
            )}
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>

      <AlertDialog.Root
        open={!!submitError}
        onOpenChange={(open) => {
          if (!open) setSubmitError(null);
        }}
      >
        <AlertDialog.Portal>
          <AlertDialog.Overlay className="fixed inset-0 bg-black/40 z-[60]" />
          <AlertDialog.Content className="fixed left-1/2 top-1/2 z-[70] w-full max-w-md -translate-x-1/2 -translate-y-1/2 rounded-lg bg-white p-6 shadow-lg">
            <AlertDialog.Title className="text-lg font-semibold mb-2 text-red-700">
              {transaction
                ? "Could not save changes"
                : "Could not create transaction"}
            </AlertDialog.Title>
            <AlertDialog.Description className="text-sm text-zinc-700 whitespace-pre-wrap">
              {submitError}
            </AlertDialog.Description>
            <div className="mt-5 flex justify-end">
              <AlertDialog.Action asChild>
                <button
                  type="button"
                  className="px-4 py-2 bg-zinc-900 text-white rounded-md hover:bg-zinc-800 transition-colors"
                >
                  Close
                </button>
              </AlertDialog.Action>
            </div>
          </AlertDialog.Content>
        </AlertDialog.Portal>
      </AlertDialog.Root>
    </>
  );
}
