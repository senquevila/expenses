import { toast } from "sonner";
import { create } from "zustand";
import { notifyError } from "@/_libs/notify";
import type { Money } from "@/_models/money.model";
import type {
  CreateTransactionRequest,
  Transaction,
  UpdateTransactionRequest,
} from "@/_models/transaction.model";
import { transactionService } from "@/_services/transaction.service";

type FetchParams = {
  page?: number;
  description?: string;
  date_from?: string;
  date_to?: string;
  period?: number;
  account?: number;
};

interface TransactionState {
  transactions: Transaction[];
  total: Money | null;
  loading: boolean;
  error: string | null;
  page: number;
  totalCount: number;
  pageSize: number;
  totalPages: number;
  hasNext: boolean;
  hasPrevious: boolean;
  fetchParams: FetchParams;

  fetchAll: (params?: FetchParams) => Promise<void>;
  add: (data: CreateTransactionRequest) => Promise<void>;
  edit: (id: number, data: UpdateTransactionRequest) => Promise<void>;
  split: (
    id: number,
    parts: { account: number; amount: number }[],
  ) => Promise<void>;
  remove: (id: number) => Promise<void>;
}

export const useTransactionStore = create<TransactionState>((set, get) => ({
  transactions: [],
  total: null,
  loading: false,
  error: null,
  page: 1,
  totalCount: 0,
  pageSize: 20,
  totalPages: 1,
  hasNext: false,
  hasPrevious: false,
  fetchParams: {},

  fetchAll: async (params) => {
    set({ loading: true, error: null, fetchParams: params ?? {} });
    try {
      const data = await transactionService.getAll(params);
      const pageSize = data.next ? data.results.length : get().pageSize;
      const totalPages = Math.ceil(data.count / pageSize) || 1;
      set({
        transactions: data.results,
        total: data.total ?? null,
        totalCount: data.count,
        pageSize,
        totalPages,
        hasNext: data.next !== null,
        hasPrevious: data.previous !== null,
        page: params?.page ?? 1,
      });
    } catch (error) {
      notifyError("Failed to fetch transactions", error);
    } finally {
      set({ loading: false });
    }
  },

  add: async (data) => {
    set({ loading: true, error: null });
    try {
      const newTransaction = await transactionService.create(data);
      set((state) => ({
        transactions: [...state.transactions, newTransaction],
      }));
      toast.success("Transaction created");
      // errors propagate: TransactionForm shows them in its error dialog
    } finally {
      set({ loading: false });
    }
  },

  edit: async (id, data) => {
    set({ loading: true, error: null });
    try {
      await transactionService.patch(id, data);
      toast.success("Transaction updated");
      const { fetchAll, fetchParams } = get();
      await fetchAll(fetchParams);
      // errors propagate: TransactionForm shows them in its error dialog
    } finally {
      set({ loading: false });
    }
  },

  split: async (id, parts) => {
    await transactionService.split(id, parts);
    toast.success("Transaction split");
    // the parent drops out of the listing and its parts come in
    const { fetchAll, fetchParams } = get();
    await fetchAll(fetchParams);
  },

  remove: async (id) => {
    set({ loading: true, error: null });
    try {
      await transactionService.delete(id);
      set((state) => ({
        transactions: state.transactions.filter((t) => t.id !== id),
      }));
      toast.success("Transaction deleted");
    } catch (error) {
      toast.error("Failed to delete transaction");
      throw error;
    } finally {
      set({ loading: false });
    }
  },
}));
