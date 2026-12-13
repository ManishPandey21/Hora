"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { en, type UiKey } from "./ui/en";
import { hi } from "./ui/hi";
import { te } from "./ui/te";
import { ta } from "./ui/ta";
import { kn } from "./ui/kn";
import { ml } from "./ui/ml";
import { bn } from "./ui/bn";
import { mr } from "./ui/mr";
import { gu } from "./ui/gu";
import gHi from "./glossary/hi.json";
import gTe from "./glossary/te.json";
import gTa from "./glossary/ta.json";
import gKn from "./glossary/kn.json";
import gMl from "./glossary/ml.json";
import gBn from "./glossary/bn.json";
import gMr from "./glossary/mr.json";
import gGu from "./glossary/gu.json";

export type Lang = "en" | "hi" | "te" | "ta" | "kn" | "ml" | "bn" | "mr" | "gu";

/** Languages in the header menu, each named in its own script. */
export const LANGUAGES: { code: Lang; name: string; english: string }[] = [
  { code: "en", name: "English", english: "English" },
  { code: "hi", name: "हिन्दी", english: "Hindi" },
  { code: "te", name: "తెలుగు", english: "Telugu" },
  { code: "ta", name: "தமிழ்", english: "Tamil" },
  { code: "kn", name: "ಕನ್ನಡ", english: "Kannada" },
  { code: "ml", name: "മലയാളം", english: "Malayalam" },
  { code: "bn", name: "বাংলা", english: "Bengali" },
  { code: "mr", name: "मराठी", english: "Marathi" },
  { code: "gu", name: "ગુજરાતી", english: "Gujarati" },
];

const STORAGE_KEY = "hora.lang";

type Glossary = Record<string, Record<string, string>>;
const DICTS: Record<Lang, Partial<Record<UiKey, string>>> = { en, hi, te, ta, kn, ml, bn, mr, gu };
const GLOSSARIES: Partial<Record<Lang, Glossary>> = {
  hi: gHi as Glossary,
  te: gTe as Glossary,
  ta: gTa as Glossary,
  kn: gKn as Glossary,
  ml: gMl as Glossary,
  bn: gBn as Glossary,
  mr: gMr as Glossary,
  gu: gGu as Glossary,
};

export type Params = Record<string, string | number>;

function fill(msg: string, params?: Params): string {
  if (!params) return msg;
  return msg.replace(/\{(\w+)\}/g, (m, k: string) => (k in params ? String(params[k]) : m));
}

const YOGA_PATTERNS: [RegExp, string, string[]][] = [
  [/^(\w+) Yoga \(Pancha Mahapurusha\)$/, "{x} Yoga (Pancha Mahapurusha)", ["yoga_part"]],
  [/^(\w+) Vipareeta Raja Yoga$/, "{x} Vipareeta Raja Yoga", ["yoga_part"]],
  [/^Neecha Bhanga \((\w+)\)$/, "Neecha Bhanga ({x})", ["planet"]],
  [/^Debilitation \((\w+)\)$/, "Debilitation ({x})", ["planet"]],
  [/^Grahan Dosha \((\w+)-(\w+)\)$/, "Grahan Dosha ({x}-{y})", ["planet", "planet"]],
];

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

export interface Translator {
  lang: Lang;
  setLang: (l: Lang) => void;
  /** UI string for `key`, English when the language lacks it. */
  t: (key: UiKey, params?: Params) => string;
  /** Native term only (inside sentences); English returns the identifier unchanged. */
  term: (category: string, id: string) => string;
  /** Standalone term: "native (English)"; English returns the identifier unchanged. */
  termLabel: (category: string, id: string) => string;
  yoga: (name: string) => string;
  yogaLabel: (name: string) => string;
  ordinal: (n: number) => string;
  /** Date like fmtDate() in English; "21 नवंबर 1979" style with the glossary month otherwise. */
  date: (d: string | Date, opts?: { long?: boolean; time?: boolean; utc?: boolean }) => string;
}

export function makeTranslator(lang: Lang, setLang: (l: Lang) => void = () => {}): Translator {
  const dict = DICTS[lang];
  const g = GLOSSARIES[lang];
  const term = (category: string, id: string) => (g?.[category]?.[id] ?? id);
  const termLabel = (category: string, id: string) => {
    const n = term(category, id);
    return n === id ? id : `${n} (${id})`;
  };
  const yoga = (name: string) => {
    if (!g) return name;
    const fixed = term("yoga", name);
    if (fixed !== name) return fixed;
    for (const [rx, key, cats] of YOGA_PATTERNS) {
      const m = name.match(rx);
      if (m) {
        const pattern = term("yoga_pattern", key);
        if (pattern === key) return name;
        const parts = cats.map((c, i) => term(c, m[i + 1]));
        return pattern.replace("{x}", parts[0]).replace("{y}", parts[1] ?? "");
      }
    }
    return name;
  };
  const ordinal = (n: number) => {
    if (g) {
      const v = g.house_ordinal?.[String(n)];
      if (v) return v;
    }
    const s = n % 100 >= 10 && n % 100 <= 20 ? "th" : ({ 1: "st", 2: "nd", 3: "rd" } as Record<number, string>)[n % 10] ?? "th";
    return `${n}${s}`;
  };
  const date = (d: string | Date, opts: { long?: boolean; time?: boolean; utc?: boolean } = {}) => {
    const dt = typeof d === "string" ? new Date(d) : d;
    if (Number.isNaN(dt.getTime())) return String(d);
    if (!g) {
      // English keeps the browser-locale format the app always used.
      const tz = opts.utc ? { timeZone: "UTC" } : {};
      return opts.time
        ? dt.toLocaleString(undefined, { year: "numeric", month: opts.long ? "long" : "short", day: "numeric", hour: "2-digit", minute: "2-digit", ...tz })
        : dt.toLocaleDateString(undefined, { year: "numeric", month: opts.long ? "long" : "short", day: "numeric", ...tz });
    }
    const u = !!opts.utc;
    const day = String(u ? dt.getUTCDate() : dt.getDate()).padStart(2, "0");
    const mon = term("month", MONTHS[u ? dt.getUTCMonth() : dt.getMonth()]);
    const hh = String(u ? dt.getUTCHours() : dt.getHours()).padStart(2, "0");
    const mm = String(u ? dt.getUTCMinutes() : dt.getMinutes()).padStart(2, "0");
    const time = opts.time ? `, ${hh}:${mm}` : "";
    return `${day} ${mon} ${u ? dt.getUTCFullYear() : dt.getFullYear()}${time}`;
  };
  return {
    lang,
    setLang,
    t: (key, params) => fill(dict[key] ?? en[key], params),
    term,
    termLabel,
    yoga,
    yogaLabel: (name) => {
      const n = yoga(name);
      return n === name ? name : `${n} (${name})`;
    },
    ordinal,
    date,
  };
}

const Ctx = createContext<Translator>(makeTranslator("en"));

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");
  useEffect(() => {
    const saved = window.localStorage.getItem(STORAGE_KEY) as Lang | null;
    if (saved && saved in DICTS) setLangState(saved);
  }, []);
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);
  const setLang = useCallback((l: Lang) => {
    window.localStorage.setItem(STORAGE_KEY, l);
    setLangState(l);
  }, []);
  const value = useMemo(() => makeTranslator(lang, setLang), [lang, setLang]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useT(): Translator {
  return useContext(Ctx);
}
