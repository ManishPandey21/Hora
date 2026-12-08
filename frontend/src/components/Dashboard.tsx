"use client";

import { useState } from "react";
import {
  LayoutGrid, Clock, ScrollText, Sparkles, Download, Grid2x2, Diamond,
} from "lucide-react";
import type { Kundali } from "@/lib/types";
import OverviewTab from "./tabs/OverviewTab";
import DashaTab from "./tabs/DashaTab";
import PredictionsTab from "./tabs/PredictionsTab";
import YogasTab from "./tabs/YogasTab";
import { fmtDate } from "@/lib/astro";

type TabId = "overview" | "dasha" | "predictions" | "yogas";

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
];

export default function Dashboard({
  k,
  initialStyle,
}: {
  k: Kundali;
  initialStyle: "north" | "south";
}) {
  const [tab, setTab] = useState<TabId>("overview");
  const [style, setStyle] = useState<"north" | "south">(initialStyle);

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
          <h2 className="font-serif text-2xl text-indigo-night">
            {k.meta.name || "Kundali"}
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
          <button onClick={() => window.print()} className="btn-ghost" title="Download / print PDF report">
            <Download size={15} /> PDF
          </button>
        </div>
      </div>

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
          <PredictionsTab k={k} />
        </section>
        <section className={tab === "yogas" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>Yogas &amp; Doshas</PrintHeading>
          <YogasTab yogas={k.yogas} />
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
