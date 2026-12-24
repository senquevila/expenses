"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import apiClient from "@/_libs/api/client";
import { parseApiError } from "@/_libs/api/error";
import { useT } from "@/_libs/i18n";
import { Button } from "@/_libs/ui/button";
import { Input } from "@/_libs/ui/input";
import { Label } from "@/_libs/ui/label";

export default function LoginPage() {
  const router = useRouter();
  const t = useT();
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const { data } = await apiClient.post(
        "auth/login/",
        Object.fromEntries(new FormData(e.currentTarget)),
      );
      localStorage.setItem("token", data.token);
      router.replace("/");
    } catch (err) {
      setError(parseApiError(err) ?? t("login.failed"));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex h-screen items-center justify-center bg-zinc-50">
      <form
        onSubmit={onSubmit}
        className="w-80 space-y-4 rounded-lg bg-white p-6 shadow"
      >
        <h1 className="text-xl font-semibold">Expenses</h1>
        <div className="space-y-2">
          <Label htmlFor="username">{t("login.username")}</Label>
          <Input
            id="username"
            name="username"
            autoComplete="username"
            required
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="password">{t("login.password")}</Label>
          <Input
            id="password"
            name="password"
            type="password"
            autoComplete="current-password"
            required
          />
        </div>
        {error && <p className="text-sm text-red-600">{error}</p>}
        <Button type="submit" className="w-full" disabled={loading}>
          {loading ? t("login.loading") : t("login.submit")}
        </Button>
        <p className="text-center text-sm text-zinc-500">
          {t("login.noAccount")}{" "}
          <Link href="/signup/" className="font-medium text-zinc-900 underline">
            {t("login.signup")}
          </Link>
        </p>
      </form>
    </div>
  );
}
