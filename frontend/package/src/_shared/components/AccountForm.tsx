"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Popover, PopoverContent, PopoverTrigger } from "@/_libs/ui/popover";
import {
  ACCOUNT_TYPES,
  type Account,
  type CreateAccountRequest,
  CreateAccountRequestSchema,
} from "@/_models/account.model";
import {
  ACCOUNT_ICON_GROUPS,
  AccountIcon,
} from "@/_shared/components/AccountIcon";
import { useAccountStore } from "@/_store/account.store";

interface AccountFormProps {
  onCancel?: () => void;
  account?: Account;
}

export default function AccountForm({ onCancel, account }: AccountFormProps) {
  const { add, edit, remove } = useAccountStore();

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<CreateAccountRequest>({
    resolver: zodResolver(CreateAccountRequestSchema),
    defaultValues: account
      ? {
          name: account.name,
          sign: account.sign,
          account_type: account.account_type as (typeof ACCOUNT_TYPES)[number],
          is_valid: account.is_valid,
          icon: account.icon ?? "",
        }
      : {
          name: "",
          sign: 1,
          account_type: "FIX",
          is_valid: true,
          icon: "",
        },
  });

  const selectedIcon = watch("icon");
  const [iconPickerOpen, setIconPickerOpen] = useState(false);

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
        <span className="block text-sm font-medium text-zinc-700">Icon</span>
        <Popover open={iconPickerOpen} onOpenChange={setIconPickerOpen}>
          <PopoverTrigger asChild>
            <button
              type="button"
              aria-label={`Icon: ${selectedIcon || "default"}`}
              className="mt-1 flex items-center gap-2 border border-zinc-300 rounded-md p-2 hover:bg-zinc-50"
            >
              <AccountIcon icon={selectedIcon} className="size-5" />
              <span className="text-sm text-zinc-600">
                {selectedIcon || "Choose icon"}
              </span>
            </button>
          </PopoverTrigger>
          <PopoverContent align="start" className="w-auto bg-white p-2">
            <div className="max-h-80 space-y-3 overflow-y-auto">
              {Object.entries(ACCOUNT_ICON_GROUPS).map(([group, icons]) => (
                <div key={group}>
                  <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-zinc-400">
                    {group}
                  </p>
                  <div className="grid grid-cols-7 gap-1">
                    {Object.entries(icons).map(([key, Icon]) => (
                      <button
                        key={key}
                        type="button"
                        onClick={() => {
                          setValue("icon", selectedIcon === key ? "" : key);
                          setIconPickerOpen(false);
                        }}
                        aria-label={key}
                        aria-pressed={selectedIcon === key}
                        title={key}
                        className={`flex items-center justify-center p-2 rounded-md border transition-colors ${
                          selectedIcon === key
                            ? "border-zinc-900 bg-zinc-900 text-white"
                            : "border-zinc-200 text-zinc-600 hover:bg-zinc-100"
                        }`}
                      >
                        <Icon className="size-4" aria-hidden="true" />
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </PopoverContent>
        </Popover>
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
