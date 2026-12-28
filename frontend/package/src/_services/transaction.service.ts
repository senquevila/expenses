import apiClient from "@/_libs/api/client";

import {
  type CreateTransactionRequest,
  type Transaction,
  TransactionSchema,
  type TransactionsResponse,
  TransactionsResponseSchema,
  type UpdateTransactionRequest,
} from "@/_models/transaction.model";

export const transactionService = {
  async getAll(params?: {
    page?: number;
    description?: string;
    date_from?: string;
    date_to?: string;
    period?: number;
    account?: number;
  }): Promise<TransactionsResponse> {
    const response = await apiClient.get("transactions/", { params });
    return TransactionsResponseSchema.parse(response.data);
  },

  async getById(id: number): Promise<Transaction> {
    const response = await apiClient.get(`transactions/${id}/`);
    return TransactionSchema.parse(response.data);
  },

  async create(data: CreateTransactionRequest): Promise<Transaction> {
    const response = await apiClient.post("transactions/", data);
    return TransactionSchema.parse(response.data);
  },

  async getByUpload(uploadId: number): Promise<TransactionsResponse> {
    const response = await apiClient.get("transactions/", {
      params: { upload: uploadId, ordering: "-created" },
    });
    return TransactionsResponseSchema.parse(response.data);
  },

  async update(id: number, data: UpdateTransactionRequest): Promise<void> {
    await apiClient.put(`transactions/${id}/`, data);
  },

  async patch(id: number, data: UpdateTransactionRequest): Promise<void> {
    await apiClient.patch(`transactions/${id}/`, data);
  },

  // all parts or none; the backend checks they add up to the parent's amount
  async split(
    id: number,
    parts: { account: number; amount: number }[],
  ): Promise<void> {
    await apiClient.post(`transactions/${id}/split/`, { parts });
  },

  async delete(id: number): Promise<void> {
    await apiClient.delete(`transactions/${id}/`);
  },
};
