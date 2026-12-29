"use client";

import {
  ArrowLeft,
  ArrowLeftRight,
  Calendar,
  CreditCard,
  Landmark,
  LayoutDashboard,
  Link2,
  LogOut,
  PiggyBank,
  Play,
  RotateCcw,
  Settings as SettingsIcon,
  Upload,
  Wallet,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import apiClient from "@/_libs/api/client";
import { useT } from "@/_libs/i18n";
import { usePrefsStore } from "@/_store/prefs.store";

export function AppLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const isLogin = /^\/(login|signup)/.test(pathname ?? ""); // public pages
  const [authed, setAuthed] = useState(false);
  const [mounted, setMounted] = useState(false); // prefs live in localStorage: skip SSR markup
  const t = useT();
  const { lang, theme } = usePrefsStore();

  useEffect(() => setMounted(true), []);

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () =>
      document.documentElement.classList.toggle(
        "dark",
        theme === "dark" || (theme === "system" && media.matches),
      );
    apply();
    media.addEventListener("change", apply);
    return () => media.removeEventListener("change", apply);
  }, [theme]);

  // ponytail: client-side guard only; the API itself enforces auth
  useEffect(() => {
    if (isLogin) return;
    if (localStorage.getItem("token")) setAuthed(true);
    else router.replace("/login/");
  }, [isLogin, router]);

  const logout = async () => {
    await apiClient.post("auth/logout/").catch(() => {}); // revoke server-side; leave anyway
    localStorage.removeItem("token");
    setAuthed(false);
    router.replace("/login/");
  };

  // Budgets is its own section: own menu, and a link back to Expenses
  const inBudgets = pathname?.startsWith("/budgets") ?? false;
  const budgetsNav = [
    { path: "/budgets", label: t("nav.budgets"), icon: PiggyBank },
  ];
  const sectionSwitch = inBudgets
    ? { path: "/", label: t("nav.backToExpenses"), icon: ArrowLeft }
    : { path: "/budgets", label: t("nav.budgetsApp"), icon: PiggyBank };
  const expensesNav = [
    { path: "/", label: t("nav.dashboard"), icon: LayoutDashboard },
    { path: "/periods", label: t("nav.periods"), icon: Calendar },
    { path: "/accounts", label: t("nav.accounts"), icon: Wallet },
    {
      path: "/transactions",
      label: t("nav.transactions"),
      icon: ArrowLeftRight,
    },
    { path: "/uploads", label: t("nav.uploads"), icon: Upload },
    { path: "/loans", label: t("nav.loans"), icon: CreditCard },
    { path: "/savings", label: t("nav.savings"), icon: Landmark },
    { path: "/subscriptions", label: t("nav.subscriptions"), icon: RotateCcw },
    { path: "/associations", label: t("nav.associations"), icon: Link2 },
    { path: "/programs", label: t("nav.programs"), icon: Play },
    { path: "/settings", label: t("nav.settings"), icon: SettingsIcon },
  ];
  const navItems = inBudgets ? budgetsNav : expensesNav;
  const SwitchIcon = sectionSwitch.icon;

  const isActive = (path: string) => {
    if (path === "/") {
      return pathname === "/";
    }
    return pathname?.startsWith(path);
  };

  if (!mounted) return null;
  if (isLogin) return <>{children}</>;
  if (!authed) return null;

  return (
    <div className="flex h-screen w-full">
      {/* Side Navigation */}
      <aside className="theme-fixed w-64 bg-zinc-900 text-white flex flex-col">
        <div className="p-6 border-b border-zinc-800">
          <h1 className="flex items-center gap-3 text-xl font-semibold">
            {/* same file Next serves as the favicon (src/app/icon.svg) */}
            {/* biome-ignore lint/performance/noImgElement: static export, no image optimizer */}
            <img src="/icon.svg" alt="" className="size-8" />
            {inBudgets ? t("nav.budgetsApp") : "Expenses"}
          </h1>
        </div>
        <nav className="flex-1 min-h-0 overflow-y-auto p-4">
          <ul className="space-y-2">
            {navItems.map((item) => {
              const Icon = item.icon;
              const active = isActive(item.path);

              return (
                <li key={item.path}>
                  <Link
                    href={item.path}
                    className={`flex items-center gap-3 px-4 py-3 rounded-lg transition-colors ${
                      active
                        ? "bg-zinc-800 text-white"
                        : "text-zinc-400 hover:bg-zinc-800/50 hover:text-white"
                    }`}
                  >
                    <Icon className="size-5" />
                    <span>{item.label}</span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
        <Link
          href={sectionSwitch.path}
          className="mx-4 mt-4 flex items-center gap-3 px-4 py-3 rounded-lg border border-zinc-700 text-zinc-300 hover:bg-zinc-800/50 hover:text-white"
        >
          <SwitchIcon className="size-5" />
          <span>{sectionSwitch.label}</span>
        </Link>
        <button
          type="button"
          onClick={logout}
          className="m-4 flex items-center gap-3 px-4 py-3 rounded-lg text-zinc-400 hover:bg-zinc-800/50 hover:text-white"
        >
          <LogOut className="size-5" />
          <span>{t("nav.logout")}</span>
        </button>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-auto bg-zinc-50">{children}</main>
    </div>
  );
}
