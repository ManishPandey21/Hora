"use client";

import { appPath } from "@/lib/appPath";


import { useState } from "react";
import Link from "next/link";
import { Sun, Moon, Stars, Pencil, AlertCircle, Beaker, Languages } from "lucide-react";
import BirthForm from "@/components/BirthForm";
import Dashboard from "@/components/Dashboard";
import MatchView from "@/components/MatchView";
import PanchangView from "@/components/PanchangView";
import PrashnaView from "@/components/PrashnaView";
import type { BirthInput, Kundali } from "@/lib/types";
import { LANGUAGES, useT, type Lang } from "@/i18n";

export default function Home() {
  const T = useT();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [kundali, setKundali] = useState<Kundali | null>(null);
  const [style, setStyle] = useState<"north" | "south">("north");
  const [showForm, setShowForm] = useState(true);
  const [lastInput, setLastInput] = useState<BirthInput | null>(null);
  const [lastRectified, setLastRectified] = useState(false);
  const [mode, setMode] = useState<"kundali" | "match" | "panchang" | "prashna">("kundali");
  const [matchBusy, setMatchBusy] = useState(false);
  const [panchangBusy, setPanchangBusy] = useState(false);
  const [prashnaBusy, setPrashnaBusy] = useState(false);

  // Returns whether a new chart arrived. A language switch (keepOnError) leaves
  // the current chart and request untouched when the recalculation fails.
  async function fetchKundali(
    input: BirthInput, rectified: boolean, lang: Lang = T.lang, keepOnError = false,
  ): Promise<boolean> {
    input = { ...input, lang };
    setLoading(true);
    setError("");
    if (!keepOnError) {
      setLastRectified(rectified);
      setStyle(input.chart_style);
      setLastInput(input);
    }
    try {
      const res = await fetch(appPath("/api/kundali"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(input),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || data.detail || T.t("common.calcFailed"));
        if (!keepOnError) setKundali(null);
        return false;
      }
      const k = data as Kundali;
      k.rectified = rectified;
      setKundali(k);
      setShowForm(false);
      if (keepOnError) setLastInput(input);
      return true;
    } catch (e) {
      setError(String(e));
      return false;
    } finally {
      setLoading(false);
    }
  }

  const handleSubmit = (input: BirthInput) => fetchKundali(input, false);

  function applyRectified(hour: number, minute: number, second: number) {
    if (!lastInput) return;
    fetchKundali({ ...lastInput, hour, minute, second }, true);
  }

  // A new language recomputes the chart from the last request, rectified time
  // included, so engine sentences and the PDF come back in that language.
  async function changeLang(l: Lang) {
    const previous = T.lang;
    T.setLang(l); // the matching screen recomputes its own result
    if (lastInput && kundali && !(await fetchKundali(lastInput, lastRectified, l, true))) {
      T.setLang(previous); // the chart stays in its language, so the menu does too
    }
  }

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 md:px-6 md:py-10">
      {/* Masthead */}
      <header className="mb-8 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="relative flex h-11 w-11 items-center justify-center rounded-full border border-gold/40 bg-gradient-to-br from-ivory-100 to-ivory-200">
            <Sun size={18} className="text-gold" />
            <Moon size={11} className="absolute bottom-1.5 right-1.5 text-indigo-ink/60" />
          </div>
          <div>
            <h1 className="font-serif text-xl leading-tight text-indigo-night md:text-2xl">
              {T.t("common.appTitle")}
            </h1>
            <p className="text-xs text-indigo-ink/55">
              {T.t("common.tagline")}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <label className="no-print inline-flex items-center gap-1.5 rounded-lg border border-gold-pale bg-white px-2 py-1 text-xs text-indigo-ink/75">
            <Languages size={14} className="text-gold" aria-hidden />
            <span className="sr-only">{T.t("common.language")}</span>
            <select
              value={T.lang}
              disabled={loading || matchBusy || panchangBusy || prashnaBusy}
              onChange={(e) => changeLang(e.target.value as Lang)}
              aria-label={T.t("common.language")}
              className="bg-transparent py-0.5 text-xs outline-none"
            >
              {LANGUAGES.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.code === "en" ? l.name : `${l.name} (${l.english})`}
                </option>
              ))}
            </select>
          </label>
          {mode === "kundali" && kundali && !showForm && (
            <button onClick={() => setShowForm(true)} className="btn-ghost no-print">
              <Pencil size={14} /> {T.t("common.editDetails")}
            </button>
          )}
        </div>
      </header>

      <nav className="no-print mb-6 flex justify-center" aria-label={T.t("match.modeMatching")}>
        <div className="inline-flex rounded-full border border-gold-pale bg-white p-1 text-sm">
          {(["kundali", "match", "panchang", "prashna"] as const).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setMode(m)}
              aria-pressed={mode === m}
              className={`rounded-full px-4 py-1.5 transition-colors ${
                mode === m ? "bg-indigo-night text-white" : "text-indigo-ink/70 hover:text-indigo-night"
              }`}
            >
              {T.t(m === "kundali" ? "match.modeKundali" : m === "match" ? "match.modeMatching" : m === "panchang" ? "pc.mode" : "sp.pr.mode")}
            </button>
          ))}
        </div>
      </nav>

      <div className={mode === "match" ? "" : "hidden"}>
        <MatchView onBusy={setMatchBusy} />
      </div>

      <div className={mode === "panchang" ? "" : "hidden"}>
        <PanchangView kundali={kundali} onBusy={setPanchangBusy} />
      </div>

      <div className={mode === "prashna" ? "" : "hidden"}>
        <PrashnaView kundali={kundali} onBusy={setPrashnaBusy} />
      </div>

      <div className={mode === "kundali" ? "" : "hidden"}>
      {/* Intro (only before first chart) */}
      {!kundali && (
        <section className="mb-7 flex items-start gap-3 rounded-2xl border border-gold-pale/70 bg-gradient-to-r from-ivory-100 to-ivory-50 p-5">
          <Stars size={18} className="mt-0.5 shrink-0 text-gold" />
          <p className="text-sm leading-relaxed text-indigo-ink/75">
            {T.t("common.intro").split("{book}")[0]}
            <em>{T.t("common.introBook")}</em>
            {T.t("common.intro").split("{book}")[1]}
          </p>
        </section>
      )}

      {error && (
        <div className="mb-5 flex items-start gap-2 rounded-xl border border-saffron/30 bg-saffron/10 px-4 py-3 text-sm text-saffron">
          <AlertCircle size={16} className="mt-0.5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Form + dashboard layout */}
      {!kundali ? (
        <div className="mx-auto max-w-2xl">
          <BirthForm onSubmit={handleSubmit} loading={loading} />
        </div>
      ) : (
        <div className="space-y-6">
          {showForm && (
            <div className="mx-auto max-w-2xl no-print">
              <BirthForm onSubmit={handleSubmit} loading={loading} />
            </div>
          )}
          <Dashboard
            // A new chart (another person, a rectified time or another language) remounts the
            // dashboard, so no AI reading of the previous chart survives under the new one.
            key={`${kundali.meta.birth_utc}|${kundali.meta.latitude}|${kundali.meta.longitude}|${kundali.meta.ayanamsa}|${!!kundali.rectified}|${kundali.meta.lang ?? "en"}`}
            k={kundali}
            initialStyle={style}
            base={lastInput!}
            onApplyRectified={(h, m, s) => applyRectified(h, m, s)}
          />
        </div>
      )}
      </div>

      <footer className="mt-12 border-t border-gold-pale/60 pt-5 text-center text-[11px] leading-relaxed text-indigo-ink/45 no-print">
        {T.t("common.footer")}
        {!process.env.NEXT_PUBLIC_BASE_PATH && !process.env.NEXT_PUBLIC_VANSHAVALI_URL && <span className="mt-2 block">
          <Link
            href="/admin/benchmark"
            className="inline-flex items-center gap-1 text-indigo-ink/45 transition-colors hover:text-gold"
          >
            <Beaker size={11} /> {T.t("common.validation")}
          </Link>
        </span>}
      </footer>
    </main>
  );
}
