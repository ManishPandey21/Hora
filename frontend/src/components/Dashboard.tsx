"use client";

import { appPath } from "@/lib/appPath";


import { useState } from "react";
import {
  LayoutGrid, Clock, ScrollText, Sparkles, Download, Grid2x2, Diamond,
  Gem, Target, Loader2, Printer, Star, Gauge, Grid3x3, CalendarRange, Orbit, Compass, Aperture, Crosshair,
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
import SpecializedTab, { type SpecializedAi } from "./tabs/SpecializedTab";
import KpTab from "./tabs/KpTab";
import PdfExportModal from "./PdfExportModal";
import type { AiState } from "./AiReading";
import { aiNeeds, type SectionId } from "@/lib/specialized";
import RectifyModal from "./RectifyModal";
import EssentialsCard from "./EssentialsCard";
import { useT } from "@/i18n";
import type { UiKey } from "@/i18n/ui/en";

type TabId = "overview" | "dasha" | "predictions" | "yogas" | "strength" | "ashtakavarga" | "varshaphal" | "gochar" | "jaimini" | "specialized" | "kp" | "remedies";

function PrintHeading({ children }: { children: React.ReactNode }) {
  return (
    <h2 className="mb-4 hidden font-serif text-xl text-indigo-night print:block">{children}</h2>
  );
}

const TABS: { id: TabId; label: UiKey; print: UiKey; icon: typeof LayoutGrid }[] = [
  { id: "overview", label: "common.tab.overview", print: "common.print.overview", icon: LayoutGrid },
  { id: "dasha", label: "common.tab.dasha", print: "common.print.dasha", icon: Clock },
  { id: "predictions", label: "common.tab.predictions", print: "common.print.predictions", icon: ScrollText },
  { id: "yogas", label: "common.tab.yogas", print: "common.print.yogas", icon: Sparkles },
  { id: "strength", label: "common.tab.strength", print: "common.print.strength", icon: Gauge },
  { id: "ashtakavarga", label: "common.tab.ashtakavarga", print: "common.print.ashtakavarga", icon: Grid3x3 },
  { id: "varshaphal", label: "common.tab.varshaphal", print: "common.print.varshaphal", icon: CalendarRange },
  { id: "gochar", label: "common.tab.gochar", print: "common.print.gochar", icon: Orbit },
  { id: "jaimini", label: "common.tab.jaimini", print: "common.print.jaimini", icon: Compass },
  { id: "specialized", label: "sp.tab", print: "sp.print", icon: Aperture },
  { id: "kp", label: "kp.tab", print: "kp.print", icon: Crosshair },
  { id: "remedies", label: "common.tab.remedies", print: "common.print.remedies", icon: Gem },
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
  const T = useT();
  const [tab, setTab] = useState<TabId>("overview");
  const [style, setStyle] = useState<"north" | "south">(initialStyle);
  const [showRectify, setShowRectify] = useState(false);
  const [pdfLoading, setPdfLoading] = useState(false);
  // AI readings are lifted here so the Predictions/Remedies tabs and the PDF
  // export share a single generation (no duplicate LLM calls).
  const [aiPrediction, setAiPrediction] = useState<string | null>(null);
  const [aiRemedies, setAiRemedies] = useState<string | null>(null);
  const [aiVarsha, setAiVarsha] = useState<string | null>(null);
  const [showPdf, setShowPdf] = useState(false);
  const [spAi, setSpAiState] = useState<SpecializedAi>({ bcp: { status: "idle" }, sudarshana: { status: "idle" }, bnn: { status: "idle" } });
  const [spView, setSpViewState] = useState({ bcp: false, sudarshana: false, bnn: false });
  const setSpAi = (m: keyof SpecializedAi, st: AiState) => setSpAiState((cur) => ({ ...cur, [m]: st }));
  const setSpView = (m: keyof SpecializedAi, on: boolean) => setSpViewState((cur) => ({ ...cur, [m]: on }));
  const [kpAi, setKpAi] = useState<AiState>({ status: "idle" });
  const [kpView, setKpView] = useState(false);

  // Pull the detailed AI reading, the Varshaphal synthesis and (only when the
  // reading is unavailable) the remedies, if a key is configured. Reuses any
  // already generated in the tabs; the calls run in parallel. Silent no-op
  // when no LLM is available.
  async function gatherAi(need: { predictions: boolean; varshaphal: boolean }): Promise<{ pred?: string; rem?: string; varsha?: string }> {
    const ask = (route: string, cached: string | null, save: (v: string) => void): Promise<string | undefined> =>
      cached
        ? Promise.resolve(cached)
        : fetch(appPath(route), {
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
    if (!need.predictions && !need.varshaphal) return {};
    const [pred, varsha] = await Promise.all([
      need.predictions ? ask("/api/predict", aiPrediction, setAiPrediction) : Promise.resolve(undefined),
      need.varshaphal && k.varshaphal ? ask("/api/varshaphal", aiVarsha, setAiVarsha) : Promise.resolve(undefined),
    ]);
    // The full horoscope report includes its own Remedies section (8), so a
    // separate AI-remedies call is only needed when the report is unavailable.
    const rem = pred || !need.predictions ? undefined : await ask("/api/remedies", aiRemedies, setAiRemedies);
    return { pred, rem, varsha };
  }

  async function downloadPdf(sections: SectionId[]) {
    setShowPdf(false);
    setPdfLoading(true);
    try {
      const ai = await gatherAi(aiNeeds(sections));
      const res = await fetch(appPath("/api/export-pdf"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          kundali: k,
          chart_style: style,
          rectified: !!k.rectified,
          predictions_markdown: ai.pred,
          remedies_markdown: ai.rem,
          varshaphal_markdown: ai.varsha,
          sections,
        }),
      });
      if (!res.ok) {
        const d = await res.json().catch(() => ({}));
        alert(T.t("common.pdfFailed", { error: d.error || res.statusText }));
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
      alert(T.t("common.pdfError", { error: String(e) }));
    } finally {
      setPdfLoading(false);
    }
  }

  const birth = new Date(k.meta.birth_utc);
  const localBirth = new Date(birth.getTime() + k.meta.tz_offset_hours * 3600 * 1000);
  const birthStr = T.date(localBirth, { long: true, time: true, utc: true });
  const prefix = (id: TabId) => TABS.find((x) => x.id === id)!.print;

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="card flex flex-wrap items-center gap-4 p-5">
        <div>
          <h2 className="flex items-center gap-2 font-serif text-2xl text-indigo-night">
            {k.meta.name || T.t("common.kundali")}
            {k.rectified && (
              <span className="chip border-saffron/40 bg-saffron/10 text-[11px] text-saffron">
                <Star size={11} className="mr-1" /> {T.t("common.rectified")}
              </span>
            )}
          </h2>
          <p className="text-sm text-indigo-ink/65">
            {birthStr} · {k.meta.place || `${k.meta.latitude.toFixed(2)}, ${k.meta.longitude.toFixed(2)}`}
          </p>
          <p className="mt-0.5 text-xs text-indigo-ink/50">
            {T.t("common.lagnaLine", {
              sign: T.term("sign", k.lagna.sign),
              dms: k.lagna.dms,
              nak: T.term("nakshatra", k.dasha.moon_nakshatra),
            })}{" "}
            {k.dasha.active.mahadasha
              ? T.t("common.mahadasha", { lord: T.term("planet", k.dasha.active.mahadasha) })
              : T.t("common.cycleComplete")}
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
              title={T.t("common.northTitle")}
            >
              <Diamond size={13} /> {T.t("common.north")}
            </button>
            <button
              onClick={() => setStyle("south")}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
                style === "south" ? "bg-indigo-ink text-ivory-50" : "text-indigo-ink/70"
              }`}
              title={T.t("common.southTitle")}
            >
              <Grid2x2 size={13} /> {T.t("common.south")}
            </button>
          </div>
          <button onClick={() => setShowRectify(true)} className="btn-ghost" title={T.t("common.rectifyTitle")}>
            <Target size={15} /> {T.t("common.rectify")}
          </button>
          <button onClick={() => window.print()} className="btn-ghost" title={T.t("common.printTitle")}>
            <Printer size={15} /> {T.t("common.print")}
          </button>
          <button onClick={() => setShowPdf(true)} disabled={pdfLoading} className="btn-primary" title={T.t("common.pdfTitle")}>
            {pdfLoading ? <Loader2 size={15} className="animate-spin" /> : <Download size={15} />}
            {T.t("common.pdf")}
          </button>
        </div>
      </div>

      {showPdf && <PdfExportModal onClose={() => setShowPdf(false)} onDownload={downloadPdf} />}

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

      <EssentialsCard k={k} />

      {/* Tabs: the detailed chapters below the essentials */}
      <div className="no-print">
        <h3 className="mb-1 text-[11px] uppercase tracking-wide text-indigo-ink/50">{T.t("ess.chapters")}</h3>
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
                {T.t(t.label)}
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
          <PrintHeading>{T.t(prefix("overview"))}</PrintHeading>
          <OverviewTab k={k} style={style} />
        </section>
        <section className={tab === "dasha" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>{T.t(prefix("dasha"))}</PrintHeading>
          <DashaTab dasha={k.dasha} dashas={k.dashas} zone={k.meta} />
        </section>
        <section className={tab === "predictions" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>{T.t(prefix("predictions"))}</PrintHeading>
          <PredictionsTab k={k} aiText={aiPrediction} setAiText={setAiPrediction} />
        </section>
        <section className={tab === "yogas" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>{T.t(prefix("yogas"))}</PrintHeading>
          <YogasTab k={k} />
        </section>
        <section className={tab === "strength" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>{T.t(prefix("strength"))}</PrintHeading>
          <StrengthTab k={k} />
        </section>
        <section className={tab === "ashtakavarga" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>{T.t(prefix("ashtakavarga"))}</PrintHeading>
          <AshtakavargaTab k={k} />
        </section>
        <section className={tab === "varshaphal" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>{T.t(prefix("varshaphal"))}</PrintHeading>
          <VarshaphalTab k={k} aiText={aiVarsha} setAiText={setAiVarsha} />
        </section>
        <section className={tab === "gochar" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>{T.t(prefix("gochar"))}</PrintHeading>
          <GocharTab k={k} />
        </section>
        <section className={tab === "jaimini" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>{T.t(prefix("jaimini"))}</PrintHeading>
          <JaiminiTab k={k} />
        </section>
        <section className={tab === "specialized" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>{T.t(prefix("specialized"))}</PrintHeading>
          <SpecializedTab k={k} ai={spAi} setAi={setSpAi} view={spView} setView={setSpView} />
        </section>
        <section className={tab === "kp" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>{T.t(prefix("kp"))}</PrintHeading>
          <KpTab k={k} ai={kpAi} setAi={setKpAi} view={kpView} setView={setKpView} />
        </section>
        <section className={tab === "remedies" ? "block" : "hidden print:block print-break"}>
          <PrintHeading>{T.t(prefix("remedies"))}</PrintHeading>
          <RemediesTab k={k} aiText={aiRemedies} setAiText={setAiRemedies} />
        </section>
      </div>

      {/* Print-only footer */}
      <div className="hidden text-center text-[10px] text-indigo-ink/50 print:block">
        {T.t("common.printFooter", {
          date: T.date(new Date().toISOString()),
          engine: k.meta.engine,
          ayanamsa: k.meta.ayanamsa,
          value: k.meta.ayanamsa_value,
        })}
      </div>
    </div>
  );
}
