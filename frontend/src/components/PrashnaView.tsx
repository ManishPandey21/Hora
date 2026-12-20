"use client";

import { appPath } from "@/lib/appPath";


import { useEffect, useRef, useState } from "react";
import { AlertCircle, HelpCircle, Loader2, Send } from "lucide-react";
import PlaceSearch, { type Place } from "@/components/PlaceSearch";
import { offsetFor } from "@/components/PanchangView";
import KundaliChart from "@/components/charts/KundaliChart";
import AiReading, { fetchReading, type AiState } from "@/components/AiReading";
import { vargaModel } from "@/lib/chart";
import { placeNow, hm } from "@/lib/panchang";
import { offsetAtInstant } from "@/lib/timezone";
import { parseVerdict, stripVerdict } from "@/lib/specialized";
import type { Kundali, Prashna } from "@/lib/types";
import { useT } from "@/i18n";
import type { UiKey } from "@/i18n/ui/en";

function Fact({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="rounded-lg border border-gold-pale/70 bg-ivory-50 p-3">
      <div className="text-[10px] font-semibold uppercase tracking-wide text-indigo-ink/50">{label}</div>
      <div className="mt-1 text-sm text-indigo-night">{children}</div>
    </div>
  );
}

const VERDICT_STYLE = {
  yes: "border-emerald-300 bg-emerald-50 text-emerald-800",
  no: "border-rose-300 bg-rose-50 text-rose-800",
  mixed: "border-gold/50 bg-gold/10 text-indigo-night",
} as const;

/** Prashna (horary): a chart for this moment at the asker's place, read for one question.
 *  The question goes only to the AI route; the engine gets the moment and place. */
export default function PrashnaView({ kundali, onBusy }: { kundali: Kundali | null; onBusy?: (b: boolean) => void }) {
  const T = useT();
  const [place, setPlace] = useState<(Place & { fallbackTz?: number }) | null>(null);
  const [question, setQuestion] = useState("");
  const [chart, setChart] = useState<Prashna | null>(null);
  const [asked, setAsked] = useState("");
  const [ai, setAi] = useState<AiState>({ status: "idle" });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const requestId = useRef(0);

  useEffect(() => onBusy?.(loading || ai.status === "loading"), [loading, ai.status, onBusy]);

  // The loaded chart's place is a convenient default until the user picks another.
  const chartKey = kundali ? `${kundali.meta.latitude},${kundali.meta.longitude}` : "";
  useEffect(() => {
    if (!kundali || place) return;
    const { latitude, longitude, place: label, tz_offset_hours } = kundali.meta;
    setPlace({ label: label || `${latitude.toFixed(2)}, ${longitude.toFixed(2)}`, latitude, longitude, timezone: "", fallbackTz: tz_offset_hours });
    fetch(appPath(`/api/timezone?lat=${latitude}&lon=${longitude}`))
      .then((r) => r.json())
      .then((d) => d.timezone && setPlace((cur) => (cur && cur.latitude === latitude && cur.longitude === longitude ? { ...cur, timezone: d.timezone } : cur)))
      .catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chartKey]);

  async function ask() {
    if (!place) return;
    const id = ++requestId.current;
    const q = question.trim();
    setLoading(true);
    setError("");
    setChart(null);
    setAi({ status: "idle" });
    const now = new Date();
    // The offset in force right now at the place (DST included); without a zone, the
    // date-based estimate.
    const tz = (place.timezone ? offsetAtInstant(place.timezone, now) : null)
      ?? offsetFor(place, placeNow(place.fallbackTz ?? 0, now).date);
    try {
      const res = await fetch(appPath("/api/prashna"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          at_utc: now.toISOString().slice(0, 19) + "Z",
          latitude: place.latitude, longitude: place.longitude, tz_offset_hours: tz,
          place_label: place.label, lang: T.lang,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (id !== requestId.current) return;
      if (!res.ok) {
        setError(typeof data.detail === "string" ? data.detail : data.error || T.t("sp.pr.failed"));
        return;
      }
      const p = data as Prashna;
      setChart(p);
      setAsked(q);
      setLoading(false);
      if (q) {
        setAi({ status: "loading" });
        const r = await fetchReading("/api/predictions/prashna", { prashna: p, question: q, lang: T.lang });
        if (id === requestId.current) setAi(r);
      }
    } catch (e) {
      if (id === requestId.current) setError(String(e));
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }

  const verdict = ai.status === "done" ? parseVerdict(ai.markdown) : null;
  const shown: AiState = ai.status === "done" ? { status: "done", markdown: stripVerdict(ai.markdown) } : ai;

  return (
    <div className="space-y-5">
      <div className="card space-y-4 p-5">
        <div className="flex items-start gap-3">
          <HelpCircle size={20} className="mt-0.5 shrink-0 text-gold" />
          <div>
            <h2 className="font-serif text-xl text-indigo-night">{T.t("sp.pr.title")}</h2>
            <p className="mt-1 text-sm text-indigo-ink/65">{T.t("sp.pr.intro")}</p>
          </div>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-indigo-ink/70">{T.t("sp.pr.place")}</label>
            <PlaceSearch value={place} onChange={setPlace} />
          </div>
          <div>
            <label htmlFor="prashna-q" className="mb-1 block text-xs font-medium text-indigo-ink/70">{T.t("sp.pr.question")}</label>
            <textarea
              id="prashna-q"
              value={question}
              maxLength={500}
              rows={3}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder={T.t("sp.pr.questionPlaceholder")}
              className="w-full rounded-lg border border-gold-pale bg-white px-3 py-2 text-sm outline-none focus:border-gold"
              data-testid="prashna-question"
            />
            <p className="mt-1 text-[11px] text-indigo-ink/50">{T.t("sp.pr.questionNote")}</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <button onClick={ask} disabled={!place || loading} className="btn-primary" data-testid="prashna-ask">
            {loading ? <Loader2 size={15} className="animate-spin" /> : <Send size={15} />}
            {loading ? T.t("sp.pr.asking") : T.t("sp.pr.ask")}
          </button>
          {!question.trim() && <span className="text-xs text-indigo-ink/50">{T.t("sp.pr.needQuestion")}</span>}
        </div>
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-saffron/30 bg-saffron/10 px-4 py-3 text-sm text-saffron">
          <AlertCircle size={16} className="mt-0.5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {chart && (
        <div className="space-y-5" data-testid="prashna-result">
          {asked && (
            <div className="card flex flex-wrap items-center gap-3 p-4">
              <p className="min-w-0 flex-1 text-sm italic text-indigo-night">“{asked}”</p>
              {verdict && (
                <span className={`rounded-full border px-3 py-1 text-sm font-semibold ${VERDICT_STYLE[verdict]}`} data-testid="prashna-verdict">
                  {T.t("sp.pr.verdict")}: {T.t(`sp.pr.${verdict}`)}
                </span>
              )}
            </div>
          )}
          <AiReading state={shown} testId="prashna-reading" />

          <div className="card p-5">
            <p className="mb-3 text-xs text-indigo-ink/55">{T.t("sp.pr.moment", { time: chart.moment_local.replace("T", " ") })}</p>
            <div className="grid gap-5 md:grid-cols-2">
              {(["D1", "D9"] as const).map((v) => {
                const m = vargaModel(chart.vargas[v], T);
                return (
                  <KundaliChart key={v} style="north" lagnaSign={m.lagnaSign} placements={m.placements}
                    details={m.details} title={v === "D1" ? T.t("sp.pr.chart") : T.t("sp.pr.navamsa")} />
                );
              })}
            </div>
          </div>

          <div className="card space-y-4 p-5">
            <h3 className="font-serif text-lg text-indigo-night">{T.t("sp.pr.factors")}</h3>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Fact label={T.t("sp.pr.lagna")}>
                {T.t("sp.pr.lagnaLine", { sign: T.term("sign", chart.lagna.sign), dms: chart.lagna.dms, lord: T.term("planet", chart.lagna.lord) })}
              </Fact>
              <Fact label={T.t("sp.pr.moon")}>
                {T.t("sp.pr.moonLine", { sign: T.term("sign", chart.moon.sign), house: T.ordinal(chart.moon.house), nak: T.term("nakshatra", chart.moon.nakshatra) })}
                <div className="text-xs text-indigo-ink/55">{T.t("sp.pr.moonLeaves", { time: chart.moon.next_sign_change.at.replace("T", " ").slice(0, 16) })}</div>
              </Fact>
              <Fact label={T.t("sp.pr.arudha")}>
                {T.t("sp.pr.arudhaLine", { sign: T.term("sign", chart.arudha_lagna.sign), house: T.ordinal(chart.arudha_lagna.house) })}
              </Fact>
              <Fact label={T.t("sp.pr.hora")}>
                {chart.panchang.hora_lord ? T.term("planet", chart.panchang.hora_lord) : "—"}
                <div className="text-xs text-indigo-ink/55">
                  {T.term("weekday", chart.panchang.weekday)}
                  {chart.panchang.tithi ? ` · ${T.term("tithi", chart.panchang.tithi.name)}` : ""}
                  {chart.panchang.choghadiya ? ` · ${T.term("choghadiya", chart.panchang.choghadiya.name)} ${hm(chart.panchang.choghadiya.start)}–${hm(chart.panchang.choghadiya.end)}` : ""}
                </div>
              </Fact>
            </div>
            <div>
              <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-indigo-ink/55">{T.t("sp.pr.moonAspects")}</h4>
              {chart.moon.aspects.length ? (
                <ul className="space-y-1 text-sm text-indigo-ink/85" data-testid="prashna-aspects">
                  {chart.moon.aspects.map((a) => (
                    <li key={a.planet}>
                      <span className="font-medium text-indigo-night">{T.term("planet", a.planet)}</span>{" "}
                      · {T.t(`sp.asp.${a.aspect}` as UiKey)} ·{" "}
                      <span className={a.state === "ithasala" ? "text-emerald-700" : "text-saffron"}>
                        {T.t(a.state === "ithasala" ? "sp.pr.applying" : "sp.pr.separating")}
                      </span>{" "}
                      · {T.t("sp.pr.orb", { orb: a.orb.toFixed(1) })}
                      {a.hours_to_exact != null && ` · ${T.t("sp.pr.exactIn", { h: a.hours_to_exact })}`}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-indigo-ink/60">{T.t("sp.pr.noAspects")}</p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
