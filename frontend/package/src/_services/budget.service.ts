import apiClient from "@/_libs/api/client";
import {
  type Budget,
  BudgetSchema,
  type BudgetStatus,
  BudgetStatusSchema,
  BudgetsResponseSchema,
} from "@/_models/budget.model";

export const budgetService = {
  async getByPeriod(periodId: number): Promise<Budget | null> {
    const response = await apiClient.get(`budgets/?period=${periodId}`);
    return BudgetsResponseSchema.parse(response.data).results[0] ?? null;
  },

  async generate(periodId: number): Promise<Budget> {
    const response = await apiClient.post("budgets/generate/", {
      period: periodId,
    });
    return BudgetSchema.parse(response.data);
  },

  async getStatus(budgetId: number): Promise<BudgetStatus> {
    const response = await apiClient.get(`budgets/${budgetId}/status/`);
    return BudgetStatusSchema.parse(response.data);
  },

  async setAmount(
    budgetId: number,
    account: number,
    amount: number,
  ): Promise<BudgetStatus> {
    const response = await apiClient.post(`budgets/${budgetId}/set_amount/`, {
      account,
      amount: amount.toFixed(2),
    });
    return BudgetStatusSchema.parse(response.data);
  },
};
