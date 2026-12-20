"use client";

import { appPath } from "@/lib/appPath";


import { useEffect, useRef, useState } from "react";
import { AlertCircle, CheckCircle2, Info, Loader2, Search, XCircle } from "lucide-react";
import type { Place } from "@/components/PlaceSearch";
import type { Direction, MuhurtaActivity, MuhurtaResult, MuhurtaWindow } from "@/lib/types";
import { civilWeekday, hm, scoreBand, type Natal } from "@/lib/panchang";
import { useT, type Translator } from "@/i18n";
import type { UiKey } from "@/i18n/ui/en";

const ACTIVITIES: MuhurtaActivity[] = ["marriage", "griha_pravesh", "vehicle", "business", "travel", "naming"];
const DIRECTIONS: Direction[] = ["east", "west", "north", "south"];
const SPANS = [7, 15, 30, 60, 90];

const BAND_STYLE = {
  excellent: "bg-emerald-50 text-emerald-700 border-emerald-200",
  good: "bg-sky-50 text-sky-700 border-sky-200",
  fair: "bg-amber-50 text-amber-700 border-amber-200",
};


export default function MuhurtaFinder({
  place, tzFor, defaultStart, natal, onBusy,
}: {
  place: Place;
  tzFor: (date: string) => number;
  defaultStart: string;
  natal: Natal | null;
  onBusy?: (b: boolean) => void;
}) {
  const T = useT();
  const [activity, setActivity] = useState<MuhurtaActivity>("marriage");
  const [start, setStart] = useState(defaultStart);
  const [days, setDays] = useState(30);
  const [direction, setDirection] = useState<Direction | "">("");
  const [personal, setPersonal] = useState(!!natal);
  const [result, setResult] = useState<MuhurtaResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const requestId = useRef(0);

  useEffect(() => setStart(defaultStart), [defaultStart]);
  useEffect(() => setPersonal(!!natal), [natal]);
  useEffect(() => onBusy?.(loading), [loading, onBusy]);
  // Results belong to the inputs that produced them: any change drops them (and
  // any search still running).
  useEffect(() => {
    requestId.current++;
    setResult(null);
    setLoading(false);
  }, [place.latitude, place.longitude, activity, start, days, direction, personal]);

  async function find() {
    const id = ++requestId.current;
    setLoading(true);
    setError("");
    try {
      const body = {
        activity, start_date: start, days,
        latitude: place.latitude, longitude: place.longitude, tz_offset_hours: tzFor(start),
        place_label: place.label, lang: T.lang,
        ...(place.timezone ? { timezone: place.timezone } : {}), // per-day offsets across DST changes
        ...(activity === "travel" && direction ? { direction } : {}),
        ...(personal && natal ? natal : {}), // the natal Moon's two indices and the chart's ayanamsa, nothing else
      };
      const res = await fetch(appPath("/api/muhurta"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await res.json().catch(() => ({}));
      if (id !== requestId.current) return;
      if (!res.ok) {
        setError(typeof data.detail === "string" ? data.detail : data.error || T.t("pc.mu.failed"));
        setResult(null);
        return;
      }
      setResult(data as MuhurtaResult);
    } catch (e) {
      if (id === requestId.current) setError(String(e));
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }

  return (
    <div className="space-y-5" data-testid="muhurta-finder">
      <section className="card space-y-4 p-5">
        <p className="text-sm leading-relaxed text-indigo-ink/70">{T.t("pc.mu.intro")}</p>
        <div className="grid gap-4 md:grid-cols-3">
          <div>
            <label className="label" htmlFor="mu-activity">{T.t("pc.mu.activity")}</label>
            <select id="mu-activity" className="input" value={activity} onChange={(e) => setActivity(e.target.value as MuhurtaActivity)} data-testid="mu-activity">
              {ACTIVITIES.map((a) => <option key={a} value={a}>{T.t(`pc.mu.act.${a}` as UiKey)}</option>)}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="mu-start">{T.t("pc.mu.from")}</label>
            <input id="mu-start" type="date" className="input" value={start} onChange={(e) => e.target.value && setStart(e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="mu-days">{T.t("pc.mu.days")}</label>
            <select id="mu-days" className="input" value={days} onChange={(e) => setDays(Number(e.target.value))}>
              {SPANS.map((n) => <option key={n} value={n}>{T.t("pc.mu.daysN", { n })}</option>)}
            </select>
          </div>
          {activity === "travel" && (
            <div>
              <label className="label" htmlFor="mu-dir">{T.t("pc.mu.direction")}</label>
              <select id="mu-dir" className="input" value={direction} onChange={(e) => setDirection(e.target.value as Direction | "")}>
                <option value="">{T.t("pc.mu.anyDirection")}</option>
                {DIRECTIONS.map((d) => <option key={d} value={d}>{T.t(`pc.mu.dir.${d}` as UiKey)}</option>)}
              </select>
            </div>
          )}
        </div>
        <label className={`flex items-start gap-2 text-sm ${natal ? "text-indigo-ink/80" : "text-indigo-ink/40"}`}>
          <input type="checkbox" className="mt-1" checked={personal && !!natal} disabled={!natal} onChange={(e) => setPersonal(e.target.checked)} data-testid="mu-personal" />
          <span>
            {T.t("pc.mu.personalise")}
            <span className="block text-[11px] text-indigo-ink/50">{T.t("pc.mu.personaliseHint")}</span>
          </span>
        </label>
        <button type="button" className="btn-primary" onClick={find} disabled={loading} data-testid="mu-find">
          {loading ? <Loader2 size={15} className="animate-spin" /> : <Search size={15} />}
          {T.t(loading ? "pc.mu.finding" : "pc.mu.find")}
        </button>
      </section>

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-saffron/30 bg-saffron/10 px-4 py-3 text-sm text-saffron">
          <AlertCircle size={16} className="mt-0.5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {result && <Results r={result} T={T} />}

      <p className="flex items-start gap-2 rounded-xl border border-gold-pale bg-ivory-100/60 px-4 py-3 text-xs leading-relaxed text-indigo-ink/70" data-testid="mu-note">
        <Info size={14} className="mt-0.5 shrink-0 text-gold" /> {T.t("pc.mu.note")}
      </p>
    </div>
  );
}

function Results({ r, T }: { r: MuhurtaResult; T: Translator }) {
  return (
    <div className="space-y-4" data-testid="mu-results">
      <p className="text-sm text-indigo-night">
        <strong>{T.t("pc.mu.summary", { n: r.total_windows, days: r.days })}</strong>
        {r.total_windows > r.windows.length && <span className="text-indigo-ink/60"> {T.t("pc.mu.showing", { n: r.windows.length })}</span>}
        {r.personalised && <span className="ml-2 rounded-full bg-gold/10 px-2 py-0.5 text-xs text-gold">{T.t("pc.mu.personalised")}</span>}
      </p>
      {r.windows.length === 0 && <p className="card p-5 text-sm text-indigo-ink/70">{T.t("pc.mu.none")}</p>}
      <ol className="space-y-3">
        {r.windows.map((w, i) => <WindowCard key={i} w={w} max={r.max_score} T={T} />)}
      </ol>
      {r.blocked_days.length > 0 && (
        <details className="card p-4 text-sm">
          <summary className="cursor-pointer text-indigo-night">{T.t("pc.mu.blocked", { n: r.blocked_days.length })}</summary>
          <ul className="mt-2 grid gap-1 sm:grid-cols-2">
            {r.blocked_days.map((b) => (
              <li key={b.date} className="text-indigo-ink/70">
                {T.date(`${b.date}T00:00:00Z`, { utc: true })}: {b.reasons.map((x) => T.t(`pc.mu.reason.${x}` as UiKey)).join(", ")}
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

function checkLabel(c: MuhurtaWindow["checks"][number], T: Translator): string {
  const base = T.t(`pc.mu.rule.${c.rule}` as UiKey);
  if (c.rule === "tara_bala" && typeof c.value === "string") return `${base} · ${T.t("pc.mu.tara", { tara: T.term("tara", c.value) })}`;
  if (c.rule === "chandra_bala" && typeof c.value === "number") return `${base} · ${T.t("pc.mu.chandra", { house: T.ordinal(c.value) })}`;
  return base;
}

function WindowCard({ w, max, T }: { w: MuhurtaWindow; max: number; T: Translator }) {
  const band = scoreBand(w.score, max);
  const startDay = w.start.slice(0, 10);
  const endDay = w.end.slice(0, 10);
  return (
    <li className="card p-4" data-testid="mu-window">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="font-serif text-lg text-indigo-night">
            {T.term("weekday", civilWeekday(w.start))}, {T.date(`${startDay}T00:00:00Z`, { utc: true })} · {hm(w.start)}–{hm(w.end)}
            {endDay > startDay && <sup className="ml-0.5 text-[10px] text-gold">+1</sup>}
          </p>
          <p className="text-xs text-indigo-ink/60">
            {T.term("paksha", w.paksha)} {T.term("tithi", w.tithi_name)} · {T.term("nakshatra", w.nakshatra)} · {T.term("panchang_yoga", w.yoga)} · {T.term("karana", w.karana)}
          </p>
        </div>
        <span className={`rounded-full border px-2.5 py-0.5 text-xs ${BAND_STYLE[band]}`}>
          {T.t(`pc.mu.band.${band}` as UiKey)} · {T.t("pc.mu.score", { score: w.score, max })}
        </span>
      </div>
      <details className="mt-2 text-sm">
        <summary className="cursor-pointer text-xs text-gold">{T.t("pc.mu.checks")}</summary>
        <ul className="mt-2 grid gap-1 sm:grid-cols-2">
          {w.checks.map((c, i) => (
            <li key={i} className="flex items-start gap-1.5 text-indigo-ink/80">
              {c.ok ? <CheckCircle2 size={14} className="mt-0.5 shrink-0 text-emerald-600" /> : <XCircle size={14} className="mt-0.5 shrink-0 text-indigo-ink/30" />}
              <span>
                {checkLabel(c, T)}
                <span className="ml-1 text-[10px] uppercase tracking-wide text-indigo-ink/40">{T.t(c.hard ? "pc.mu.required" : "pc.mu.bonus")}</span>
              </span>
            </li>
          ))}
        </ul>
      </details>
    </li>
  );
}
