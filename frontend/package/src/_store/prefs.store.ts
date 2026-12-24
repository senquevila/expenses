import { create } from "zustand";
import { persist } from "zustand/middleware";

export type Lang = "en" | "es";
export type Theme = "light" | "dark" | "system";

interface PrefsState {
  lang: Lang;
  theme: Theme;
  setLang: (lang: Lang) => void;
  setTheme: (theme: Theme) => void;
}

// ponytail: per-browser prefs in localStorage; move to the backend if they must follow the user
export const usePrefsStore = create<PrefsState>()(
  persist(
    (set) => ({
      lang: "en",
      theme: "system",
      setLang: (lang) => set({ lang }),
      setTheme: (theme) => set({ theme }),
    }),
    { name: "prefs" },
  ),
);
