import { z } from "zod";
import { MoneySchema } from "@/_models/money.model";

// Decimals arrive as strings (serializers) or numbers (status): coerce both
const amount = z.coerce.number();

export const BudgetSchema = z.object({
  id: z.number(),
  period: z.number(),
  is_active: z.boolean(),
  total: MoneySchema,
  assignments: z.array(
    z.object({
      id: z.number(),
      account: z.number(),
      account_name: z.string(),
      amount,
    }),
  ),
});

export const BudgetsResponseSchema = z.object({
  results: z.array(BudgetSchema),
});

const StatusLineSchema = z.object({
  budget: amount,
  spent: amount,
  percentage: z.number().nullable(), // null when nothing is budgeted
  projected: amount,
  over_budget: z.boolean(),
});

export const BudgetStatusSchema = StatusLineSchema.extend({
  period: z.number(),
  currency: z.string(),
  days_elapsed: z.number(),
  days_in_month: z.number(),
  accounts: z.array(
    StatusLineSchema.extend({
      account: z.number(),
      account_name: z.string(),
    }),
  ),
});

export type Budget = z.infer<typeof BudgetSchema>;
export type BudgetStatus = z.infer<typeof BudgetStatusSchema>;
