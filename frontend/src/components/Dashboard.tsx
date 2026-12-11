"use client";

import { useState } from "react";
import {
  LayoutGrid, Clock, ScrollText, Sparkles, Download, Grid2x2, Diamond,
  Gem, Target, Loader2, Printer, Star, Gauge, Grid3x3, CalendarRange, Orbit, Compass,
} from "lucide-react";
import type { Kundali, BirthInput } from "@/lib/types";
import OverviewTab from "./tabs/OverviewTab";
import DashaTab from "./tabs/DashaTab";
import PredictionsTab from "./tabs/PredictionsTab";
import YogasTab from "./tabs/YogasTab";
import RemediesTab from "./tabs/RemediesTab";
import StrengthTab from "./tabs/StrengthTab";
import AshtakavargaTab from "./tabs/AshtakavargaTab";
import VarshaphalTab from "./tabs/VarshaphalTab";
import GocharTab from "./tabs/GocharTab";
import JaiminiTab from "./tabs/JaiminiTab";
import RectifyModal from "./RectifyModal";
import { fmtDate } from "@/lib/astro";

type TabId = "overview" | "dasha" | "predictions" | "yogas" | "strength" | "ashtakavarga" | "varshaphal" | "gochar" | "jaimini" | "remedies";

function PrintHeading({ children }: { children: React.ReactNode }) {
  return (
    <h2 className="mb-4 hidden font-serif text-xl text-indigo-night print:block">{children}</h2>
  );
}

const TABS: { id: TabId; label: string; icon: typeof LayoutGrid }[] = [
  { id: "overview", label: "Overview & Charts", icon: LayoutGrid },
  { id: "dasha", label: "Vimshottari Dasha", icon: Clock },
  { id: "predictions", label: "Parashara Predictions", icon: ScrollText },
  { id: "yogas", label: "Yogas & Doshas", icon: Sparkles },
  { id: "strength", label: "Strength (Bala)", icon: Gauge },
  { id: "ashtakavarga", label: "Ashtakavarga", icon: Grid3x3 },
  { id: "varshaphal", label: "Varshaphal", icon: CalendarRange },
  { id: "gochar", label: "Transits (Gochar)", icon: Orbit },
  { id: "jaimini", label: "Jaimini", icon: Compass },
  { id: "remedies", label: "Remedies", icon: Gem },
];

export default function Dashboard({
  k,
  initialStyle,
  base,
  onApplyRectified,
}: {
  k: Kundali;
  initialStyle: "north" | "south";
  base: BirthInput;
  onApplyRectified: (hour: number, minute: number, second: number, label: string) => void;
}) {
  const [tab, setTab] = useState<TabId>("overview");
  const [style, setStyle] = useState<"north" | "south">(initialStyle);
  const [showRectify, setShowRectify] = useState(false);
  const [pdfLoading, setPdfLoading] = useState(false);
  // AI readings are lifted here so the Predictions/Remedies tabs and the PDF
  // export share a single generation (no duplicate LLM calls).
  const [aiPrediction, setAiPrediction] = useState<string | null>(null);
  const [aiRemedies, setAiRemedies] = useState<string | null>(null);
  const [aiVarsha, setAiVarsha] = useState<string | null>(null);

  // Pull the detailed AI reading, the Varshaphal synthesis and (only when the
  // reading is unavailable) the remedies, if a key is configured. Reuses any
  // already generated in the tabs; the calls run in parallel. Silent no-op
  // when no LLM is available.
  async function gatherAi(): Promise<{ pred?: string; rem?: string; varsha?: string }> {
    const ask = (route: string, cached: string | null, save: (v: string) => void): Promise<string | undefined> =>
      cached
        ? Promise.resolve(cached)
        : fetch(route, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ kundali: k }),
          })
            .then((r) => r.json())
            .then((d) => {
              if (d.available && d.markdown) {
                save(d.markdown);
                return d.markdown as string;
              }
              return undefined;
            })
            .catch(() => undefined);
    const [pred, varsha] = await Promise.all([
      ask("/api/predict", aiPrediction, setAiPrediction),
      k.varshaphal ? ask("/api/varshaphal", aiVarsha, setAiVarsha) : Promise.resolve(undefined),
    ]);
    // The full horoscope report includes its own Remedies section (7), so a
    // separate AI-remedies call is only needed when the report is unavailable.
    const rem = pred ? undefined : await ask("/api/remedies", aiRemedies, setAiRemedies);
    return { pred, rem, varsha };
  }

  async function downloadPdf() {
    setPdfLoading(true);
    try {
      const ai = await gatherAi();
      const res = await fetch("/api/export-pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          kundali: k,
          chart_style: style,
          rectified: !!k.rectified,
          predictions_markdown: ai.pred,
          remedies_markdown: ai.rem,
          varshaphal_markdown: ai.varsha,
        }),
      });
      if (!res.ok) {
        const d = await res.json().catch(() => ({}));
        alert("PDF export failed: " + (d.error || res.statusText));
        return;
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${(k.meta.name || "kundali").replace(/\s+/g, "_")}_report.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (e) {
      alert("PDF export error: " + String(e));
    } finally {
      setPdfLoading(false);
    }
  }

  const birth = new Date(k.meta.birth_utc);
  const localBirth = new Date(birth.getTime() + k.meta.tz_offset_hours * 3600 * 1000);
  const birthStr =
    localBirth.toLocaleString(undefined, {
      year: "numeric", month: "long", day: "numeric",
      hour: "2-digit", minute: "2-digit", timeZone: "UTC",
    });

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="card flex flex-wrap items-center gap-4 p-5">
        <div>
          <h2 className="flex items-center gap-2 font-serif text-2xl text-indigo-night">
            {k.meta.name || "Kundali"}
            {k.rectified && (
              <span className="chip border-saffron/40 bg-saffron/10 text-[11px] text-saffron">
                <Star size={11} className="mr-1" /> Rectified
              </span>
            )}
          </h2>
          <p className="text-sm text-indigo-ink/65">
            {birthStr} · {k.meta.place || `${k.meta.latitude.toFixed(2)}, ${k.meta.longitude.toFixed(2)}`}
          </p>
          <p className="mt-0.5 text-xs text-indigo-ink/50">
            Lagna {k.lagna.sign} {k.lagna.dms} · Moon in {k.dasha.moon_nakshatra} ·{" "}
            {k.dasha.active.mahadasha
              ? `${k.dasha.active.mahadasha} Mahadasha`
              : "cycle complete"}
          </p>
        </div>

        <div className="ml-auto flex items-center gap-2 no-print">
          {/* chart style toggle */}
          <div className="inline-flex rounded-lg border border-gold-pale bg-white p-0.5">
            <button
              onClick={() => setStyle("north")}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                style === "north" ? "bg-indigo-ink text-ivory-50" : "text-indigo-ink/70"
              }`}
              title="North Indian (Diamond)"
            >
              <Diamond size={13} /> North
            </button>
            <button
              onClick={() => setStyle("south")}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                style === "south" ? "bg-indigo-ink text-ivory-50" : "text-indigo-ink/70"
              }`}
              title="South Indian (Square)"
            >
              <Grid2x2 size={13} /> South
            </button>
          </div>
          <button onClick={() => setShowRectify(true)} className="btn-ghost" title="Rectify birth time from life events">
            <Target size={15} /> Rectify
          </button>
          <button onClick={() => window.print()} className="btn-ghost" title="Print current view">
            <Printer size={15} /> Print
          </button>
          <button onClick={downloadPdf} disabled={pdfLoading} className="btn-primary" title="Download the complete multi-page PDF report">
            {pdfLoading ? <Loader2 size={15} className="animate-spin" /> : <Download size={15} />}
            Complete PDF
          </button>
        </div>
      </div>

      {showRectify && (
        <RectifyModal
          base={base}
          onClose={() => setShowRectify(false)}
          onApply={(h, m, s, label) => {
            setShowRectify(false);
            onApplyRectified(h, m, s, label);
          }}
        />
      )}

      {/* Tabs */}
      <div className="no-print">
        <div className="flex gap-1 overflow-x-auto border-b border-gold-pale">
          {TABS.map((t) => {
            const Icon = t.icon;
            const active = tab === t.id;
            return (
              <button
                key={t.id}
                onClick={() => setTab(t.id)}
                className={`tab flex items-center gap-1.5 ${active ? "tab-active" : ""}`}
              >
                <Icon size={15} />
                {t.label}
                {active && (
                  <span className="absolute inset-x-2 -bottom-px h-0.5 rounded-full bg-gold" />
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* Tab body. All panels stay mounted; inactive are hidden on screen but
          revealed when printing so the PDF is a complete report. */}
      <div className="min-h-[300px]">
        <section className={tab === "overview" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>Overview &amp; Charts</PrintHeading>
          <OverviewTab k={k} style={style} />
        </section>
        <section className={tab === "dasha" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>Vimshottari Dasha</PrintHeading>
          <DashaTab dasha={k.dasha} />
        </section>
        <section className={tab === "predictions" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>Parashara Predictions</PrintHeading>
          <PredictionsTab k={k} aiText={aiPrediction} setAiText={setAiPrediction} />
        </section>
        <section className={tab === "yogas" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>Yogas &amp; Doshas</PrintHeading>
          <YogasTab k={k} />
        </section>
        <section className={tab === "strength" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>Shadbala &amp; Bhava Bala</PrintHeading>
          <StrengthTab k={k} />
        </section>
        <section className={tab === "ashtakavarga" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>Ashtakavarga</PrintHeading>
          <AshtakavargaTab k={k} />
        </section>
        <section className={tab === "varshaphal" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>Varshaphal (Annual Chart)</PrintHeading>
          <VarshaphalTab k={k} aiText={aiVarsha} setAiText={setAiVarsha} />
        </section>
        <section className={tab === "gochar" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>Transits (Gochar) with Ashtakavarga</PrintHeading>
          <GocharTab k={k} />
        </section>
        <section className={tab === "jaimini" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>Jaimini (P.V.R. Narasimha Rao)</PrintHeading>
          <JaiminiTab k={k} />
        </section>
        <section className={tab === "remedies" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>Remedies (Upayas)</PrintHeading>
          <RemediesTab k={k} aiText={aiRemedies} setAiText={setAiRemedies} />
        </section>
      </div>

      {/* Print-only footer */}
      <div className="hidden text-center text-[10px] text-indigo-ink/50 print:block">
        Generated by Jyotish Kundali · {fmtDate(new Date().toISOString())} · Engine:{" "}
        {k.meta.engine} · Ayanamsa {k.meta.ayanamsa} ({k.meta.ayanamsa_value}°)
      </div>
    </div>
  );
}
