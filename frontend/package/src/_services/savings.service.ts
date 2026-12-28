import apiClient from "@/_libs/api/client";
import {
  type SavingsAccount,
  SavingsAccountSchema,
  type SavingsStatus,
  SavingsStatusSchema,
} from "@/_models/savings.model";

export const savingsService = {
  async create(
    name: string,
    currency: number,
    template: number | null,
  ): Promise<SavingsAccount> {
    const response = await apiClient.post("savings_accounts/", {
      name,
      currency,
      template,
    });
    return SavingsAccountSchema.parse(response.data);
  },

  async setTemplate(id: number, template: number | null): Promise<void> {
    await apiClient.patch(`savings_accounts/${id}/`, { template });
  },

  async getStatus(periodId: number): Promise<SavingsStatus> {
    const response = await apiClient.get(
      `savings_accounts/status/?period=${periodId}`,
    );
    return SavingsStatusSchema.parse(response.data);
  },

  async setBalance(
    accountId: number,
    period: number,
    field: "opening" | "real",
    value: number | null,
  ): Promise<SavingsStatus> {
    const response = await apiClient.post(
      `savings_accounts/${accountId}/set_balance/`,
      { period, [field]: value === null ? null : value.toFixed(2) },
    );
    return SavingsStatusSchema.parse(response.data);
  },
};
