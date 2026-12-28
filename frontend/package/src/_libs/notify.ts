import { toast } from "sonner";
import { parseApiError } from "@/_libs/api/error";

// toast instead of console.error: Next's dev overlay flags every console.error with the red badge
export function notifyError(message: string, error: unknown) {
  const details = parseApiError(error);
  toast.error(message, details ? { description: details } : undefined);
  console.warn(message, error);
}
