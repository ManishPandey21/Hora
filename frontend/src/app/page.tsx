"use client";

import { useState } from "react";
import Link from "next/link";
import { Sun, Moon, Stars, Pencil, AlertCircle, Beaker } from "lucide-react";
import BirthForm from "@/components/BirthForm";
import Dashboard from "@/components/Dashboard";
import type { BirthInput, Kundali } from "@/lib/types";

export default function Home() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [kundali, setKundali] = useState<Kundali | null>(null);
  const [style, setStyle] = useState<"north" | "south">("north");
  const [showForm, setShowForm] = useState(true);
  const [lastInput, setLastInput] = useState<BirthInput | null>(null);

  async function fetchKundali(input: BirthInput, rectified: boolean) {
    setLoading(true);
    setError("");
    setStyle(input.chart_style);
    setLastInput(input);
    try {
      const res = await fetch("/api/kundali", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(input),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || data.detail || "Calculation failed.");
        setKundali(null);
      } else {
        const k = data as Kundali;
        k.rectified = rectified;
        setKundali(k);
        setShowForm(false);
      }
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  }

  const handleSubmit = (input: BirthInput) => fetchKundali(input, false);

  function applyRectified(hour: number, minute: number, second: number) {
    if (!lastInput) return;
    fetchKundali({ ...lastInput, hour, minute, second }, true);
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
              Jyotish Kundali
            </h1>
            <p className="text-xs text-indigo-ink/55">
              Vedic Birth Chart &amp; Parashara (BPHS) Predictions
            </p>
          </div>
        </div>
        {kundali && !showForm && (
          <button onClick={() => setShowForm(true)} className="btn-ghost no-print">
            <Pencil size={14} /> Edit details
          </button>
        )}
      </header>

      {/* Intro (only before first chart) */}
      {!kundali && (
        <section className="mb-7 flex items-start gap-3 rounded-2xl border border-gold-pale/70 bg-gradient-to-r from-ivory-100 to-ivory-50 p-5">
          <Stars size={18} className="mt-0.5 shrink-0 text-gold" />
          <p className="text-sm leading-relaxed text-indigo-ink/75">
            A high-precision sidereal (Nirayana) birth chart computed with the Swiss Ephemeris and
            interpreted through the classical <em>Brihat Parashara Hora Shastra</em>. You get exact
            planetary positions, nakshatras &amp; padas, dignities, divisional charts, the full
            Vimshottari Dasha and detected yogas — plus a reading grounded strictly in those
            calculations.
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
            k={kundali}
            initialStyle={style}
            base={lastInput!}
            onApplyRectified={(h, m, s) => applyRectified(h, m, s)}
          />
        </div>
      )}

      <footer className="mt-12 border-t border-gold-pale/60 pt-5 text-center text-[11px] leading-relaxed text-indigo-ink/45 no-print">
        Calculations via Swiss Ephemeris (sidereal). Predictions reflect classical Jyotisha
        tradition and are offered for reflection and cultural interest, not as deterministic
        forecasts or professional advice.
        <span className="mt-2 block">
          <Link
            href="/admin/benchmark"
            className="inline-flex items-center gap-1 text-indigo-ink/45 transition-colors hover:text-gold"
          >
            <Beaker size={11} /> Validation &amp; benchmarking
          </Link>
        </span>
      </footer>
    </main>
  );
}
