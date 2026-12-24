"use client";

import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import apiClient from "@/_libs/api/client";
import { parseApiError } from "@/_libs/api/error";
import { useT } from "@/_libs/i18n";
import { Button } from "@/_libs/ui/button";
import { Input } from "@/_libs/ui/input";
import { Label } from "@/_libs/ui/label";
import { type Lang, type Theme, usePrefsStore } from "@/_store/prefs.store";

const selectClass =
  "w-full px-4 py-2 border border-zinc-300 rounded-lg bg-white focus:outline-none focus:ring-2 focus:ring-zinc-900";

function Section({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section className="bg-white p-6 rounded-lg shadow">
      <h2 className="text-xl font-semibold mb-4">{title}</h2>
      <div className="space-y-4">{children}</div>
    </section>
  );
}

export function Settings() {
  const t = useT();
  const { lang, theme, setLang, setTheme } = usePrefsStore();
  const [username, setUsername] = useState("");
  const [isStaff, setIsStaff] = useState(false);
  const [busy, setBusy] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const fail = (err: unknown) =>
    toast.error(parseApiError(err) ?? t("common.error"));

  // biome-ignore lint/correctness/useExhaustiveDependencies: load once
  useEffect(() => {
    apiClient
      .get("auth/me/")
      .then(({ data }) => {
        setUsername(data.username);
        setIsStaff(data.is_staff);
      })
      .catch(fail);
  }, []);

  async function saveUsername(e: React.FormEvent) {
    e.preventDefault();
    try {
      const { data } = await apiClient.patch("auth/me/", { username });
      setUsername(data.username);
      toast.success(t("settings.usernameSaved"));
    } catch (err) {
      fail(err);
    }
  }

  async function savePassword(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const data = Object.fromEntries(new FormData(form));
    if (data.new_password !== data.confirm_password) {
      toast.error(t("settings.passwordMismatch"));
      return;
    }
    try {
      await apiClient.post("auth/password/", data);
      form.reset();
      toast.success(t("settings.passwordSaved"));
    } catch (err) {
      fail(err);
    }
  }

  async function downloadBackup() {
    setBusy(true);
    try {
      const res = await apiClient.get("backup/", { responseType: "blob" });
      const name =
        /filename="(.+)"/.exec(res.headers["content-disposition"] ?? "")?.[1] ??
        "expenses-backup.json";
      const a = document.createElement("a");
      a.href = URL.createObjectURL(res.data);
      a.download = name;
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (err) {
      fail(err);
    } finally {
      setBusy(false);
    }
  }

  async function restoreBackup(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = ""; // allow picking the same file again
    if (!file || !window.confirm(t("settings.restoreConfirm"))) return;
    setBusy(true);
    try {
      const body = new FormData();
      body.append("file", file);
      await apiClient.post("backup/", body, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      toast.success(t("settings.restored"));
    } catch (err) {
      fail(err);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="p-8 max-w-3xl">
      <h1 className="text-3xl font-bold mb-6">{t("settings.title")}</h1>

      <div className="space-y-6">
        <Section title={t("settings.prefs")}>
          <div className="space-y-2">
            <Label htmlFor="lang">{t("settings.language")}</Label>
            <select
              id="lang"
              value={lang}
              onChange={(e) => setLang(e.target.value as Lang)}
              className={selectClass}
            >
              <option value="es">Español</option>
              <option value="en">English</option>
            </select>
          </div>
          <div className="space-y-2">
            <Label htmlFor="theme">{t("settings.theme")}</Label>
            <select
              id="theme"
              value={theme}
              onChange={(e) => setTheme(e.target.value as Theme)}
              className={selectClass}
            >
              <option value="system">{t("settings.theme.system")}</option>
              <option value="light">{t("settings.theme.light")}</option>
              <option value="dark">{t("settings.theme.dark")}</option>
            </select>
          </div>
        </Section>

        <Section title={t("settings.account")}>
          <form onSubmit={saveUsername} className="space-y-2">
            <Label htmlFor="username">{t("settings.username")}</Label>
            <div className="flex gap-2">
              <Input
                id="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                autoComplete="username"
                required
              />
              <Button type="submit">{t("settings.saveUsername")}</Button>
            </div>
          </form>

          <form onSubmit={savePassword} className="space-y-3 pt-4 border-t">
            <h3 className="font-semibold">{t("settings.password")}</h3>
            {(
              [
                [
                  "current_password",
                  "settings.currentPassword",
                  "current-password",
                ],
                ["new_password", "settings.newPassword", "new-password"],
                [
                  "confirm_password",
                  "settings.confirmPassword",
                  "new-password",
                ],
              ] as const
            ).map(([name, label, autoComplete]) => (
              <div key={name} className="space-y-2">
                <Label htmlFor={name}>{t(label)}</Label>
                <Input
                  id={name}
                  name={name}
                  type="password"
                  autoComplete={autoComplete}
                  required
                />
              </div>
            ))}
            <Button type="submit">{t("settings.savePassword")}</Button>
          </form>
        </Section>

        <Section title={t("settings.backup")}>
          <p className="text-sm text-zinc-500">
            {isStaff ? t("settings.backupHelp") : t("settings.adminOnly")}
          </p>
          <div className="flex gap-2">
            <Button onClick={downloadBackup} disabled={!isStaff || busy}>
              {t("settings.download")}
            </Button>
            <Button
              variant="outline"
              onClick={() => fileRef.current?.click()}
              disabled={!isStaff || busy}
            >
              {t("settings.restore")}
            </Button>
            <input
              ref={fileRef}
              type="file"
              accept="application/json,.json"
              onChange={restoreBackup}
              hidden
            />
          </div>
        </Section>
      </div>
    </div>
  );
}
