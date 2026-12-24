"use client";

import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";
import apiClient from "@/_libs/api/client";
import { parseApiError } from "@/_libs/api/error";
import { useT } from "@/_libs/i18n";
import { Button } from "@/_libs/ui/button";
import { Input } from "@/_libs/ui/input";
import { Label } from "@/_libs/ui/label";

type Step = "form" | "code" | "pending";

export default function SignupPage() {
  const t = useT();
  const [step, setStep] = useState<Step>("form");
  const [username, setUsername] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function call(url: string, body: object, next: Step) {
    setLoading(true);
    setError(null);
    try {
      await apiClient.post(url, body);
      setStep(next);
    } catch (err) {
      setError(parseApiError(err) ?? t("common.error"));
    } finally {
      setLoading(false);
    }
  }

  const values = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    return Object.fromEntries(new FormData(e.currentTarget));
  };

  const field = (
    name: string,
    label: string,
    props: React.ComponentProps<"input"> = {},
  ) => (
    <div className="space-y-2">
      <Label htmlFor={name}>{label}</Label>
      <Input id={name} name={name} required {...props} />
    </div>
  );

  return (
    <div className="flex h-screen items-center justify-center bg-zinc-50">
      <div className="w-80 space-y-4 rounded-lg bg-white p-6 shadow">
        <h1 className="text-xl font-semibold">{t("signup.title")}</h1>

        {step === "form" && (
          <form
            className="space-y-4"
            onSubmit={(e) => {
              const data = values(e);
              setUsername(String(data.username));
              call("auth/signup/", data, "code");
            }}
          >
            {field("username", t("login.username"), {
              autoComplete: "username",
            })}
            {field("email", t("signup.email"), {
              type: "email",
              autoComplete: "email",
            })}
            {field("password", t("login.password"), {
              type: "password",
              autoComplete: "new-password",
            })}
            {error && <p className="text-sm text-red-600">{error}</p>}
            <Button type="submit" className="w-full" disabled={loading}>
              {t("signup.submit")}
            </Button>
          </form>
        )}

        {step === "code" && (
          <form
            className="space-y-4"
            onSubmit={(e) =>
              call(
                "auth/verify/",
                { username, code: values(e).code },
                "pending",
              )
            }
          >
            <p className="text-sm text-zinc-600">{t("signup.codeSent")}</p>
            {field("code", t("signup.code"), {
              inputMode: "numeric",
              pattern: "\\d{8}",
              maxLength: 8,
              autoComplete: "one-time-code",
            })}
            {error && <p className="text-sm text-red-600">{error}</p>}
            <Button type="submit" className="w-full" disabled={loading}>
              {t("signup.verify")}
            </Button>
            <Button
              type="button"
              variant="outline"
              className="w-full"
              disabled={loading}
              onClick={async () => {
                await apiClient
                  .post("auth/resend/", { username })
                  .catch(() => {});
                toast.success(t("signup.resent"));
              }}
            >
              {t("signup.resend")}
            </Button>
          </form>
        )}

        {step === "pending" && (
          <p className="text-sm text-zinc-600">{t("signup.pending")}</p>
        )}

        <p className="text-center text-sm text-zinc-500">
          {step === "form" && `${t("signup.haveAccount")} `}
          <Link href="/login/" className="font-medium text-zinc-900 underline">
            {t("signup.backToLogin")}
          </Link>
        </p>
      </div>
    </div>
  );
}
