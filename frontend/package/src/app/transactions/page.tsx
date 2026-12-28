"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import Transactions from "@/_shared/components/Transactions";

function toInt(raw: string | null, min = 1, max = Infinity) {
  const n = raw ? Number(raw) : NaN;
  return Number.isInteger(n) && n >= min && n <= max ? n : undefined;
}

// Read from the URL on the client so the page works in the static export.
function TransactionsFromQuery() {
  const params = useSearchParams();
  return (
    <Transactions
      initialPeriod={toInt(params.get("period"))}
      initialAccount={toInt(params.get("account"))}
    />
  );
}

export default function Page() {
  return (
    <Suspense>
      <TransactionsFromQuery />
    </Suspense>
  );
}
