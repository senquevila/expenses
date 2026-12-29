import { z } from "zod";

export const ACCOUNT_TYPES = ["FIX", "VAR"] as const;

export const CreateAccountRequestSchema = z.object({
  name: z.string().min(1, "Name is required"),
  sign: z.number(),
  account_type: z.enum(["FIX", "VAR"]),
  is_valid: z.boolean(),
  icon: z.string(),
});

export const UpdateAccountRequestSchema = CreateAccountRequestSchema.partial();

// Schemas
export const AccountSchema = z.object({
  id: z.number().int().positive(),
  name: z.string(),
  sign: z.number(),
  account_type: z.string(),
  is_valid: z.boolean(),
  icon: z.string().nullish(),
  usage_position: z.number().nullish(), // rank by transaction count, then name
});

export const AccountsResponseSchema = z.object({
  count: z.number(),
  next: z.string().nullable(),
  previous: z.string().nullable(),
  results: z.array(AccountSchema),
});

// Types
export type Account = z.infer<typeof AccountSchema>;
export type CreateAccountRequest = z.infer<typeof CreateAccountRequestSchema>;
export type UpdateAccountRequest = z.infer<typeof UpdateAccountRequestSchema>;
