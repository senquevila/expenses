"use client";

import { TriangleAlert } from "lucide-react";
import Link from "next/link";
import { useT } from "@/_libs/i18n";

/** Warns that totals treat these currencies 1:1 because they have no exchange rate yet. */
export function MissingRates({ codes }: { codes?: string[] }) {
  const t = useT();
  if (!codes?.length) return null;
  return (
    <p className="-mt-4 mb-6 flex items-center gap-2 rounded-lg bg-amber-50 px-4 py-2 text-sm text-amber-800">
      <TriangleAlert className="size-4 shrink-0" />
      <span>
        {t("rates.missing")} <strong>{codes.join(", ")}</strong>.{" "}
        <Link href="/programs/" className="underline">
          {t("rates.fix")}
        </Link>
      </span>
    </p>
  );
}
