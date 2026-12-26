"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Plus, Trash2 } from "lucide-react";
import { useForm } from "react-hook-form";
import {
  ACCOUNT_TYPES,
  type Account,
  type CreateAccountRequest,
  CreateAccountRequestSchema,
} from "@/_models/account.model";
import { useAccountStore } from "@/_store/account.store";

interface AccountFormProps {
  onCancel?: () => void;
  account?: Account;
}

export default function AccountForm({ onCancel, account }: AccountFormProps) {
  const { accounts, add, edit, remove } = useAccountStore();
  const parentOptions = accounts.filter((a) => a.id !== account?.id);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<CreateAccountRequest>({
    resolver: zodResolver(CreateAccountRequestSchema),
    defaultValues: account
      ? {
          name: account.name,
          sign: account.sign,
          account_type: account.account_type as (typeof ACCOUNT_TYPES)[number],
          is_valid: account.is_valid,
          parent: account.parent?.id ?? null,
        }
      : {
          name: "",
          sign: 1,
          account_type: "FIX",
          is_valid: true,
          parent: null,
        },
  });

  const onSubmit = (data: CreateAccountRequest) => {
    if (account) {
      edit(account.id, data).then(() => onCancel?.());
    } else {
      add(data).then(() => onCancel?.());
    }
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <div>
        <label
          htmlFor="name"
          className="block text-sm font-medium text-zinc-700"
        >
          Name
        </label>
        <input
          id="name"
          type="text"
          {...register("name")}
          className="mt-1 block w-full border border-zinc-300 rounded-md shadow-sm p-2"
        />
        {errors.name && (
          <p className="text-red-500 text-sm mt-1">{errors.name.message}</p>
        )}
      </div>
      <div>
        <label
          htmlFor="account_type"
          className="block text-sm font-medium text-zinc-700"
        >
          Account Type
        </label>
        <select
          id="account_type"
          {...register("account_type")}
          className="mt-1 block w-full border border-zinc-300 rounded-md shadow-sm p-2 bg-white"
        >
          {ACCOUNT_TYPES.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
        {errors.account_type && (
          <p className="text-red-500 text-sm mt-1">
            {errors.account_type.message}
          </p>
        )}
      </div>
      <div>
        <label
          htmlFor="sign"
          className="block text-sm font-medium text-zinc-700"
        >
          Sign
        </label>
        <select
          id="sign"
          {...register("sign", { valueAsNumber: true })}
          className="mt-1 block w-full border border-zinc-300 rounded-md shadow-sm p-2 bg-white"
        >
          <option value={1}>Positive (+)</option>
          <option value={-1}>Negative (−)</option>
        </select>
        {errors.sign && (
          <p className="text-red-500 text-sm mt-1">{errors.sign.message}</p>
        )}
      </div>
      <div>
        <label
          htmlFor="parent"
          className="block text-sm font-medium text-zinc-700"
        >
          Parent Account
        </label>
        <select
          id="parent"
          {...register("parent", {
            setValueAs: (v) => (v === "" ? null : Number(v)),
          })}
          className="mt-1 block w-full border border-zinc-300 rounded-md shadow-sm p-2 bg-white"
        >
          <option value="">None</option>
          {parentOptions.map((a) => (
            <option key={a.id} value={a.id}>
              {a.name}
            </option>
          ))}
        </select>
      </div>
      <label className="flex items-center gap-2 text-sm text-zinc-700">
        <input type="checkbox" {...register("is_valid")} />
        Valid (counts in totals)
      </label>
      <div className="flex gap-2 pt-2">
        <button
          type="submit"
          className="px-4 py-2 bg-zinc-900 text-white rounded-md hover:bg-zinc-800 transition-colors flex items-center gap-2"
        >
          <Plus className="size-4" />
          {account ? "Save Changes" : "Create Account"}
        </button>
        <button
          type="button"
          onClick={() => onCancel?.()}
          className="px-4 py-2 bg-zinc-200 text-zinc-700 rounded-md hover:bg-zinc-300 transition-colors"
        >
          Cancel
        </button>
        {account && (
          <button
            type="button"
            onClick={() => remove(account.id).then(() => onCancel?.())}
            className="ml-auto px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 transition-colors flex items-center gap-2"
          >
            <Trash2 className="size-4" />
            Delete
          </button>
        )}
      </div>
    </form>
  );
}
