"use client";

import { appPath } from "@/lib/appPath";


import { useState } from "react";
import { Gem, Sparkles, BookOpen, HandCoins, AlertTriangle, Loader2, Info, ShieldCheck } from "lucide-react";
import type { Kundali } from "@/lib/types";
import { PLANET_COLOR } from "@/lib/astro";
import { renderMarkdown } from "@/lib/markdown";
import { useT } from "@/i18n";

const PURPOSE = { strengthen: "readings.remPurposeStrengthen", pacify: "readings.remPurposePacify" } as const;

function natureChip(nature: string, maraka: boolean) {
  const base = "chip ";
  if (nature === "Yogakaraka") return base + "border-gold/40 bg-gold/15 text-gold";
  if (nature === "Benefic") return base + "border-emerald-200 bg-emerald-50 text-emerald-700";
  if (nature === "Malefic") return base + "border-rose-200 bg-rose-50 text-rose-700";
  return base + "border-gold-pale bg-ivory-200 text-indigo-ink/70";
}

export default function RemediesTab({
  k,
  aiText,
  setAiText,
}: {
  k: Kundali;
  aiText: string | null;
  setAiText: (v: string | null) => void;
}) {
  const T = useT();
  const r = k.remedies;
  const [aiMode, setAiMode] = useState(false);
  const [aiStatus, setAiStatus] = useState<"idle" | "loading" | "unavailable" | "done">(
    aiText ? "done" : "idle",
  );
  const [aiReason, setAiReason] = useState("");

  if (!r) return <div className="card p-5 text-sm text-indigo-ink/70">{T.t("readings.remNone")}</div>;

  const runAI = async () => {
    setAiMode(true);
    if (aiText || aiStatus === "loading") return;
    setAiStatus("loading");
    try {
      const res = await fetch(appPath("/api/remedies"), {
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
        setAiReason(data.reason || T.t("readings.aiLayerUnavailable"));
      }
    } catch (e) {
      setAiStatus("unavailable");
      setAiReason(String(e));
    }
  };

  return (
    <div className="space-y-5">
      {/* Layer toggle */}
      <div className="card flex flex-wrap items-center gap-3 p-4 no-print">
        <span className="text-xs font-medium uppercase tracking-wide text-indigo-ink/55">{T.t("readings.remLayer")}</span>
        <div className="inline-flex rounded-lg border border-gold-pale bg-white p-0.5">
          <button
            onClick={() => setAiMode(false)}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition ${
              !aiMode ? "bg-indigo-ink text-ivory-50" : "text-indigo-ink/70"
            }`}
          >
            <BookOpen size={14} /> {T.t("readings.ruleBased")}
          </button>
          <button
            onClick={runAI}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition ${
              aiMode ? "bg-indigo-ink text-ivory-50" : "text-indigo-ink/70"
            }`}
          >
            <Sparkles size={14} /> {T.t("readings.aiSynthesis")}
          </button>
        </div>
        <span className="text-xs text-indigo-ink/45">
          {T.t("readings.remLayerHint")}
        </span>
      </div>

      {/* Functional nature */}
      <div className="card p-5">
        <h3 className="mb-3 font-serif text-lg text-indigo-night">
          {T.t("readings.remFunctionalNature", { lagna: T.term("sign", r.lagna), lord: T.term("planet", r.lagna_lord) })}
        </h3>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {Object.values(r.functional).map((f) => (
            <div key={f.planet} className="flex items-center gap-2 rounded-lg border border-gold-pale/60 bg-white px-3 py-2">
              <span className="inline-block h-2.5 w-2.5 rounded-full" style={{ backgroundColor: PLANET_COLOR[f.planet] }} />
              <span className="text-sm font-medium text-indigo-night">{T.termLabel("planet", f.planet)}</span>
              <span className={natureChip(f.nature, f.is_maraka)}>
                {T.term("nature", f.nature)}
                {f.is_maraka ? ` · ${T.term("badge", "Maraka")}` : ""}
              </span>
              <span className="ml-auto text-[11px] text-indigo-ink/45">H{f.owned_houses.join(",")}</span>
            </div>
          ))}
        </div>
      </div>

      {aiMode ? (
        <div className="card p-6">
          {aiStatus === "loading" && (
            <div className="flex items-center gap-2 text-sm text-indigo-ink/70">
              <Loader2 size={16} className="animate-spin text-gold" /> {T.t("readings.remAiLoading")}
            </div>
          )}
          {aiStatus === "unavailable" && (
            <div className="flex items-start gap-2 rounded-lg border border-gold-pale bg-ivory-100 p-3 text-sm text-indigo-ink/80">
              <Info size={16} className="mt-0.5 shrink-0 text-gold" />
              <span>{aiReason} {T.t("readings.remAiFallback")}</span>
            </div>
          )}
          {aiStatus === "done" && aiText && (
            <div>
              <div className="mb-3 flex items-center gap-2 text-xs uppercase tracking-wide text-gold">
                <Sparkles size={14} /> {T.t("readings.remAiHeader")}
              </div>
              {renderMarkdown(aiText)}
            </div>
          )}
        </div>
      ) : (
        <>
          {/* Gemstones */}
          <div className="grid gap-5 lg:grid-cols-2">
            <div className="card p-5">
              <h3 className="mb-3 flex items-center gap-2 font-serif text-lg text-indigo-night">
                <Gem size={18} className="text-emerald-600" /> {T.t("readings.remRecommendedGems")}
              </h3>
              <ul className="space-y-3">
                {r.gemstones.recommended.length === 0 && (
                  <li className="text-sm text-indigo-ink/60">{T.t("readings.remNoGem")}</li>
                )}
                {r.gemstones.recommended.map((g) => (
                  <li key={g.planet} className="rounded-lg border border-emerald-100 bg-emerald-50/40 p-3">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-indigo-night">{g.stone}</span>
                      {g.priority && (
                        <span className="chip border-gold/40 bg-gold/15 text-[10px] text-gold">{T.t("readings.remPriority")}</span>
                      )}
                      <span className="ml-auto text-xs text-indigo-ink/55">{T.termLabel("planet", g.planet)}</span>
                    </div>
                    <div className="mt-1 text-xs text-indigo-ink/70">
                      {g.metal} · {g.finger} · {T.t("readings.remWear", { day: g.day })}
                    </div>
                    <p className="mt-1 text-xs text-indigo-ink/60">{g.reason}</p>
                  </li>
                ))}
              </ul>
            </div>
            <div className="card p-5">
              <h3 className="mb-3 flex items-center gap-2 font-serif text-lg text-indigo-night">
                <AlertTriangle size={18} className="text-saffron" /> {T.t("readings.remGemCautions")}
              </h3>
              <ul className="space-y-3">
                {r.gemstones.cautions.length === 0 && (
                  <li className="text-sm text-indigo-ink/60">{T.t("readings.remNoCautions")}</li>
                )}
                {r.gemstones.cautions.map((g) => (
                  <li key={g.planet} className="rounded-lg border border-rose-100 bg-rose-50/40 p-3">
                    <div className="flex items-center gap-2">
                      <AlertTriangle size={13} className="text-rose-500" />
                      <span className="font-medium text-indigo-night">{T.t("readings.remAvoid", { stone: g.stone })}</span>
                      <span className="ml-auto text-xs text-indigo-ink/55">{T.termLabel("planet", g.planet)}</span>
                    </div>
                    <p className="mt-1 text-xs text-indigo-ink/60">{g.reason}</p>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* Mantras */}
          <div className="card p-5">
            <h3 className="mb-3 flex items-center gap-2 font-serif text-lg text-indigo-night">
              <ShieldCheck size={18} className="text-gold" /> {T.t("readings.remMantras")}
            </h3>
            <ul className="space-y-3">
              {r.mantras.length === 0 && (
                <li className="text-sm text-indigo-ink/60">{T.t("readings.remNoMantra")}</li>
              )}
              {r.mantras.map((m) => (
                <li key={m.planet} className="border-l-2 border-gold/40 pl-3">
                  <div className="text-sm font-medium text-indigo-night">
                    {T.termLabel("planet", m.planet)} · {m.deity}
                    <span className="ml-2 chip border-gold-pale bg-ivory-100 text-[10px] text-indigo-ink/70">
                      {m.purpose in PURPOSE ? T.t(PURPOSE[m.purpose as keyof typeof PURPOSE]) : m.purpose}
                    </span>
                  </div>
                  <div className="font-serif text-sm italic text-indigo-ink/85">“{m.beej_mantra}”</div>
                  <div className="text-xs text-indigo-ink/55">{m.when}</div>
                  <p className="text-xs text-indigo-ink/60">{m.reason}</p>
                </li>
              ))}
            </ul>
          </div>

          {/* Daana */}
          <div className="card p-5">
            <h3 className="mb-3 flex items-center gap-2 font-serif text-lg text-indigo-night">
              <HandCoins size={18} className="text-gold" /> {T.t("readings.remDaana")}
            </h3>
            <ul className="space-y-2">
              {r.daana.length === 0 && (
                <li className="text-sm text-indigo-ink/60">{T.t("readings.remNoDaana")}</li>
              )}
              {r.daana.map((d) => (
                <li key={d.planet} className="flex gap-2 text-sm text-indigo-ink/85">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-gold" />
                  <span>
                    <strong className="text-indigo-night">{T.termLabel("planet", d.planet)}:</strong>{" "}
                    {T.t("readings.remDonate", { items: d.items, day: d.day })}{" "}
                    <span className="text-indigo-ink/55">{d.reason}</span>
                  </span>
                </li>
              ))}
            </ul>
          </div>
        </>
      )}

      <div className="card bg-ivory-100/60 p-4">
        <ul className="space-y-1 text-xs text-indigo-ink/60">
          {r.notes.map((n, i) => (
            <li key={i}>• {n}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}
