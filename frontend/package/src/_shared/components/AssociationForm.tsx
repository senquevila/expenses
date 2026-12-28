"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Check, Plus, Trash2 } from "lucide-react";
import { useForm } from "react-hook-form";
import {
  type Association,
  type CreateAssociationRequest,
  CreateAssociationRequestSchema,
} from "@/_models/association.model";
import { useAccountStore } from "@/_store/account.store";
import { useAssociationStore } from "@/_store/association.store";

interface AssociationFormProps {
  onCancel?: () => void;
  association?: Association;
  // fixed token (e.g. a transaction description): the user only picks the account
  token?: string;
}

export default function AssociationForm({
  onCancel,
  association,
  token,
}: AssociationFormProps) {
  const { add, edit, remove } = useAssociationStore();
  const accounts = useAccountStore((s) => s.accounts);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<CreateAssociationRequest>({
    resolver: zodResolver(CreateAssociationRequestSchema),
    defaultValues: association
      ? { account: association.account.id, token: association.token }
      : { token: token ?? "" },
  });

  const onSubmit = async (data: CreateAssociationRequest) => {
    if (association) {
      await edit(association.id, data);
    } else {
      await add(data);
    }
    onCancel?.();
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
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
          className="mt-1 block w-full border border-zinc-300 rounded-md shadow-sm p-2 bg-white"
          disabled={accounts.length === 0}
        >
          <option value="">Select account</option>
          {accounts.map((a) => (
            <option key={a.id} value={a.id}>
              {a.name}
            </option>
          ))}
        </select>
        {errors.account && (
          <p className="text-red-500 text-sm mt-1">{errors.account.message}</p>
        )}
      </div>
      <div>
        <label
          htmlFor="token"
          className="block text-sm font-medium text-zinc-700"
        >
          Token
        </label>
        <input
          id="token"
          type="text"
          {...register("token")}
          readOnly={token !== undefined}
          className="mt-1 block w-full border border-zinc-300 rounded-md shadow-sm p-2 read-only:bg-zinc-100"
        />
        {errors.token && (
          <p className="text-red-500 text-sm mt-1">{errors.token.message}</p>
        )}
      </div>
      <div className="flex gap-2 pt-2">
        <button
          type="submit"
          className="px-4 py-2 bg-zinc-900 text-white rounded-md hover:bg-zinc-800 transition-colors flex items-center gap-2"
        >
          {association ? (
            <Check className="size-4" />
          ) : (
            <Plus className="size-4" />
          )}
          {association ? "Save Changes" : "Create Association"}
        </button>
        <button
          type="button"
          onClick={() => onCancel?.()}
          className="px-4 py-2 bg-zinc-200 text-zinc-700 rounded-md hover:bg-zinc-300 transition-colors"
        >
          Cancel
        </button>
        {association && (
          <button
            type="button"
            onClick={() => remove(association.id).then(() => onCancel?.())}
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
