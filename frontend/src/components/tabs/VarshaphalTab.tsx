"use client";

import { appPath } from "@/lib/appPath";


import { useState } from "react";
import { BookOpen, Info, Loader2, Sparkles } from "lucide-react";
import type { Kundali } from "@/lib/types";
import { PLANET_COLOR } from "@/lib/astro";
import { renderMarkdown } from "@/lib/markdown";
import { useT } from "@/i18n";
import { localClock, localWall } from "@/lib/birthZone";

const th = "border-b border-gold-pale/70 px-2.5 py-2 text-left text-[10px] font-semibold uppercase tracking-wide text-indigo-ink/55";
const td = "px-2.5 py-1.5 text-indigo-ink/80 tabular-nums";

function PlanetName({ p }: { p: string }) {
  const T = useT();
  return (
    <span className="inline-flex items-center gap-1.5 font-medium text-indigo-night">
      <span className="h-2 w-2 rounded-full" style={{ backgroundColor: PLANET_COLOR[p] ?? "#1e1b4b" }} />
      {T.termLabel("planet", p)}
    </span>
  );
}

function Fact({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="rounded-lg border border-gold-pale/70 bg-ivory-50 p-3">
      <div className="text-[10px] font-semibold uppercase tracking-wide text-indigo-ink/50">{label}</div>
      <div className="mt-1 text-sm text-indigo-night">{children}</div>
    </div>
  );
}

function Table({ head, children }: { head: string[]; children: React.ReactNode }) {
  return (
    <div className="overflow-x-auto rounded-lg border border-gold-pale/70">
      <table className="w-full border-collapse text-xs">
        <thead className="bg-ivory-100">
          <tr>{head.map((h) => <th key={h} className={th}>{h}</th>)}</tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

const row = "border-b border-gold-pale/40 last:border-0 even:bg-ivory-50/60";

export default function VarshaphalTab({
  k,
  aiText,
  setAiText,
}: {
  k: Kundali;
  aiText: string | null;
  setAiText: (v: string | null) => void;
}) {
  const T = useT();
  const v = k.varshaphal;
  const [aiMode, setAiMode] = useState(false);
  const [aiStatus, setAiStatus] = useState<"idle" | "loading" | "unavailable" | "done">(aiText ? "done" : "idle");
  const [aiReason, setAiReason] = useState("");
  if (!v) {
    return <div className="card p-6 text-sm text-indigo-ink/60">{T.t("timing.varshaUnavailable")}</div>;
  }
  const vl = v.varsha_lagna;
  const mu = v.muntha;

  const runAI = async () => {
    setAiMode(true);
    if (aiText || aiStatus === "loading") return;
    setAiStatus("loading");
    try {
      const res = await fetch(appPath("/api/varshaphal"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ kundali: k }),
      });
      const data = await res.json();
      if (data.available && data.markdown) {
        setAiText(data.markdown);
        setAiStatus("done");
      } else {
        setAiStatus("unavailable");
        setAiReason(data.reason || T.t("timing.varshaAiUnavailable"));
      }
    } catch (e) {
      setAiStatus("unavailable");
      setAiReason(String(e));
    }
  };

  const tab = (on: boolean) =>
    `inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition ${
      on ? "bg-indigo-ink text-ivory-50" : "text-indigo-ink/70"
    }`;

  return (
    <div className="space-y-6">
      <div className="card flex flex-wrap items-center gap-3 p-4 no-print">
        <span className="text-xs font-medium uppercase tracking-wide text-indigo-ink/55">{T.t("timing.varshaLayer")}</span>
        <div className="inline-flex rounded-lg border border-gold-pale bg-white p-0.5">
          <button onClick={() => setAiMode(false)} className={tab(!aiMode)}>
            <BookOpen size={14} /> {T.t("timing.varshaAnnualChartBtn")}
          </button>
          <button onClick={runAI} className={tab(aiMode)}>
            <Sparkles size={14} /> {T.t("timing.varshaAiSynthesisBtn")}
          </button>
        </div>
        <span className="text-xs text-indigo-ink/45">
          {T.t("timing.varshaAiHint", { n: v.mudda_dasha.length })}
        </span>
      </div>

      {aiMode ? (
        <div className="card p-6">
          {aiStatus === "loading" && (
            <div className="flex items-center gap-2 text-sm text-indigo-ink/70">
              <Loader2 size={16} className="animate-spin text-gold" /> {T.t("timing.varshaAiLoading")}
            </div>
          )}
          {aiStatus === "unavailable" && (
            <div className="flex items-start gap-2 rounded-lg border border-gold-pale bg-ivory-100 p-3 text-sm text-indigo-ink/80">
              <Info size={16} className="mt-0.5 shrink-0 text-gold" />
              <span>{aiReason} {T.t("timing.varshaAiFallback")}</span>
            </div>
          )}
          {aiStatus === "done" && aiText && (
            <div>
              <div className="mb-3 flex items-center gap-2 text-xs uppercase tracking-wide text-gold">
                <Sparkles size={14} /> {T.t("timing.varshaAiHeader", { year: v.year_number })}
              </div>
              {renderMarkdown(aiText)}
            </div>
          )}
        </div>
      ) : (
      <>
      <div className="card p-5">
        <h3 className="mb-1 font-serif text-lg text-indigo-night">{T.t("timing.varshaTitle", { year: v.year_number })}</h3>
        <p className="mb-4 text-xs text-indigo-ink/55">
          {T.t("timing.varshaIntro")}
        </p>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Fact label={T.t("timing.varshaPravesh")}>
            {T.date(localWall(v.pravesh_local), { utc: true })}, {localClock(v.pravesh_local)}
            <div className="text-xs text-indigo-ink/55">
              {T.term("weekday", v.weekday)} · {v.day_birth ? T.t("timing.varshaDay") : T.t("timing.varshaNight")} ·{" "}
              {T.t("timing.varshaNext", { date: T.date(localWall(v.next_pravesh_local), { utc: true }) })}
            </div>
          </Fact>
          <Fact label={T.t("timing.varshaLagna")}>
            {T.term("sign", vl.sign)} {vl.degree.toFixed(2)}°
            <div className="text-xs text-indigo-ink/55">
              {T.t("timing.varshaNakLord", { nakshatra: T.term("nakshatra", vl.nakshatra), lord: T.term("planet", vl.lord) })}
            </div>
          </Fact>
          <Fact label={T.term("term", "Muntha")}>
            {T.t("timing.varshaMunthaIn", { sign: T.term("sign", mu.sign), house: T.ordinal(mu.house) })}
            <div className={`text-xs ${mu.favourable_house ? "text-emerald-700" : "text-saffron"}`}>
              {T.t("timing.varshaMunthaHouse", { fav: T.term("label", mu.favourable_house ? "favourable" : "unfavourable") })} ·{" "}
              {T.t("timing.varshaLordIn", { lord: T.term("planet", mu.lord), house: T.ordinal(mu.lord_house) })}
            </div>
          </Fact>
          <Fact label={T.t("timing.varshaVarsheshwara")}>
            <span className="font-semibold">{T.termLabel("planet", v.varsheshwara)}</span>
            <div className="text-xs text-indigo-ink/55">{v.varsheshwara_basis}</div>
          </Fact>
        </div>
      </div>

      <div className="card p-5">
        <h3 className="mb-3 font-serif text-lg text-indigo-night">{T.t("timing.varshaAnnualChart")}</h3>
        <Table head={[
          T.t("timing.colPlanet"),
          T.t("timing.colSign"),
          T.t("timing.colDegree"),
          T.t("timing.colHouse"),
          T.t("timing.colNakshatra"),
          T.t("timing.colDignity"),
          T.t("timing.colFlags"),
        ]}>
          {v.planets.map((p) => (
            <tr key={p.name} className={row}>
              <td className={td}><PlanetName p={p.name} /></td>
              <td className={td}>{T.termLabel("sign", p.sign)}</td>
              <td className={td}>{p.degree.toFixed(2)}°</td>
              <td className={td}>{p.house}</td>
              <td className={td}>{T.term("nakshatra", p.nakshatra)}-{p.pada}</td>
              <td className={td}>{T.termLabel("dignity", p.dignity.status)}</td>
              <td className={td}>{[p.retrograde && "R", p.combust && "C"].filter(Boolean).join(" ")}</td>
            </tr>
          ))}
        </Table>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card p-5">
          <h3 className="mb-3 font-serif text-lg text-indigo-night">{T.t("timing.varshaPanchadhikaris")}</h3>
          <Table head={[T.t("timing.colOffice"), T.t("timing.colPlanet")]}>
            {Object.entries(v.panchadhikaris).map(([o, p]) => (
              <tr key={o} className={row}>
                <td className={td}>{T.termLabel("office", o)}</td>
                <td className={td}><PlanetName p={p} /></td>
              </tr>
            ))}
          </Table>
          <h4 className="mb-2 mt-4 text-xs font-semibold uppercase tracking-wide text-indigo-ink/55">{T.t("timing.varshaCandidates")}</h4>
          <Table head={[T.t("timing.colPlanet"), T.t("timing.colHouse"), T.t("timing.colAspectToLagna"), T.t("timing.colBala")]}>
            {v.candidates.map((c) => (
              <tr key={c.planet} className={`${row} ${c.planet === v.varsheshwara ? "!bg-amber-50" : ""}`}>
                <td className={td}><PlanetName p={c.planet} /></td>
                <td className={td}>{c.house_in_varsha}</td>
                <td className={td}>{T.term("label", c.aspect_to_lagna ?? "none")}</td>
                <td className={`${td} font-semibold`}>{c.pancha_vargiya_bala.toFixed(2)}</td>
              </tr>
            ))}
          </Table>
        </div>

        <div className="card p-5">
          <h3 className="mb-3 font-serif text-lg text-indigo-night">{T.t("timing.varshaMuddaDasha")}</h3>
          <Table head={[T.t("timing.colLord"), T.t("timing.colFrom"), T.t("timing.colTo"), T.t("timing.colDays")]}>
            {v.mudda_dasha.map((m, i) => (
              <tr key={i} className={`${row} ${m.current ? "!bg-amber-50 font-semibold" : ""}`}>
                <td className={td}><PlanetName p={m.lord} />{m.current && <span className="ml-2 text-[10px] text-gold">{T.t("timing.varshaNow")}</span>}</td>
                <td className={`${td} whitespace-nowrap`}>{T.date(localWall(m.start), { utc: true })}</td>
                <td className={`${td} whitespace-nowrap`}>{T.date(localWall(m.end), { utc: true })}</td>
                <td className={td}>{m.days.toFixed(1)}</td>
              </tr>
            ))}
          </Table>
        </div>
      </div>

      <div className="card p-5">
        <h3 className="mb-3 font-serif text-lg text-indigo-night">{T.t("timing.varshaPanchaVargiya")}</h3>
        <Table head={[
          T.t("timing.colPlanet"),
          T.t("timing.colKshetra"),
          T.t("timing.colUchcha"),
          T.t("timing.colHadda"),
          T.t("timing.colDrekkana"),
          T.t("timing.colNavamsha"),
          T.t("timing.colTotal"),
          T.t("timing.colBalaOf4"),
          T.t("timing.colClass"),
        ]}>
          {Object.entries(v.pancha_vargiya_bala).map(([n, b]) => (
            <tr key={n} className={row}>
              <td className={td}><PlanetName p={n} /></td>
              {[b.kshetra, b.uchcha, b.hadda, b.drekkana, b.navamsha, b.total].map((x, i) => (
                <td key={i} className={td}>{x.toFixed(2)}</td>
              ))}
              <td className={`${td} font-semibold text-indigo-night`}>{b.bala.toFixed(2)}</td>
              <td className={td}>{T.termLabel("bala_class", b.class)}</td>
            </tr>
          ))}
        </Table>
      </div>

      </>
      )}

      <div className="flex items-start gap-2 rounded-xl border border-gold-pale/70 bg-ivory-50 p-4 text-[11px] leading-relaxed text-indigo-ink/65">
        <Info size={14} className="mt-0.5 shrink-0 text-gold" />
        <span>
          {v.conventions} {T.t("timing.varshaNote")}
        </span>
      </div>
    </div>
  );
}
