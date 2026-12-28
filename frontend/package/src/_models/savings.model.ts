import { z } from "zod";

// Decimals arrive as numbers from status: coerce anyway
const amount = z.coerce.number();

export const SavingsAccountSchema = z.object({
  id: z.number(),
  name: z.string(),
  currency: z.number(),
  currency_code: z.string(),
  template: z.number().nullable(),
  template_name: z.string().nullable(),
  active: z.boolean(),
});

export const SavingsAccountsResponseSchema = z.object({
  results: z.array(SavingsAccountSchema),
});

export const SavingsStatusSchema = z.object({
  period: z.number(),
  total: amount,
  total_calculated: amount,
  local_currency: z.string(),
  missing_rates: z.array(z.string()).default([]),
  accounts: z.array(
    z.object({
      account: z.number(),
      account_name: z.string(),
      currency: z.string(),
      opening: amount,
      movements: amount,
      calculated: amount,
      real: amount.nullable(),
      difference: amount.nullable(),
      template: z.number().nullable(),
      template_name: z.string().nullable(),
    }),
  ),
});

export type SavingsAccount = z.infer<typeof SavingsAccountSchema>;
export type SavingsStatus = z.infer<typeof SavingsStatusSchema>;
