"use client";

import { appPath } from "@/lib/appPath";


import { useEffect, useMemo, useRef, useState } from "react";
import { AlertCircle, CalendarDays, ChevronLeft, ChevronRight, FileDown, Loader2, Moon, Sun, Sunrise, Sunset } from "lucide-react";
import PlaceSearch, { type Place } from "@/components/PlaceSearch";
import MuhurtaFinder from "@/components/MuhurtaFinder";
import type { Choghadiya, Kundali, Panchang, TimeSpan } from "@/lib/types";
import { activeIndex, hm, isNextDay, natalFromKundali, placeNow } from "@/lib/panchang";
import { formatOffset, offsetHoursFor } from "@/lib/timezone";
import { useT, type Translator } from "@/i18n";

const QUALITY_STYLE: Record<string, string> = {
  good: "border-emerald-200 bg-emerald-50 text-emerald-800",
  neutral: "border-gold-pale bg-ivory-100 text-indigo-ink/80",
  bad: "border-rose-200 bg-rose-50 text-rose-800",
};

/** UTC offset at the place on the given date (DST-aware when the zone is known). */
export function offsetFor(place: Place & { fallbackTz?: number }, date: string): number {
  if (place.timezone) {
    const [y, m, d] = date.split("-").map(Number);
    return offsetHoursFor(place.timezone, y, m, d, 12, 0);
  }
  return place.fallbackTz ?? Math.round((place.longitude / 15) * 2) / 2;
}

function shiftDate(date: string, days: number): string {
  const t = new Date(`${date}T00:00:00Z`);
  t.setUTCDate(t.getUTCDate() + days);
  return t.toISOString().slice(0, 10);
}

export default function PanchangView({ kundali, onBusy }: { kundali: Kundali | null; onBusy?: (b: boolean) => void }) {
  const T = useT();
  const [tab, setTab] = useState<"day" | "muhurta">("day");
  const [place, setPlace] = useState<(Place & { fallbackTz?: number }) | null>(null);
  const [placeFromChart, setPlaceFromChart] = useState(false);
  const [date, setDate] = useState(() => placeNow(-new Date().getTimezoneOffset() / 60).date);
  const [dateTouched, setDateTouched] = useState(false);
  const pickDate = (d: string) => {
    setDateTouched(true);
    setDate(d);
  };
  const [p, setP] = useState<Panchang | null>(null);
  const [loading, setLoading] = useState(false);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [muBusy, setMuBusy] = useState(false);
  const [error, setError] = useState("");
  const [, setTick] = useState(0);
  const requestId = useRef(0);

  useEffect(() => onBusy?.(loading || pdfLoading || muBusy), [loading, pdfLoading, muBusy, onBusy]);
  useEffect(() => {
    const i = setInterval(() => setTick((n) => n + 1), 60_000); // moves the "now" marker
    return () => clearInterval(i);
  }, []);

  // The loaded chart's place is the default until the user picks another.
  const chartKey = kundali ? `${kundali.meta.latitude},${kundali.meta.longitude}` : "";
  useEffect(() => {
    if (!kundali || (place && !placeFromChart)) return;
    const { latitude, longitude, place: label, tz_offset_hours } = kundali.meta;
    const base = { label: label || `${latitude.toFixed(2)}, ${longitude.toFixed(2)}`, latitude, longitude, timezone: "", fallbackTz: tz_offset_hours };
    setPlace(base);
    setPlaceFromChart(true);
    fetch(appPath(`/api/timezone?lat=${latitude}&lon=${longitude}`))
      .then((r) => r.json())
      .then((d) => d.timezone && setPlace((cur) => (cur && cur.latitude === latitude && cur.longitude === longitude ? { ...cur, timezone: d.timezone } : cur)))
      .catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chartKey]);

  const tz = place ? offsetFor(place, date) : 0;
  // Until the user picks a date, "today" means today at the place, not in the browser.
  useEffect(() => {
    if (place && !dateTouched) setDate(placeNow(tz).date);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [place?.latitude, place?.longitude, place?.timezone]);
  // A stable object, so the Muhurta finder's "personalise" choice is not reset on every render.
  const natal = useMemo(() => natalFromKundali(kundali), [kundali]);

  useEffect(() => {
    if (!place || !/^\d{4}-\d{2}-\d{2}$/.test(date)) return;
    const id = ++requestId.current;
    setLoading(true);
    setError("");
    fetch(appPath("/api/panchang"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ date, latitude: place.latitude, longitude: place.longitude, tz_offset_hours: tz,
                             place_label: place.label, lang: T.lang }), // Lahiri, the almanac standard
    })
      .then(async (res) => {
        const data = await res.json().catch(() => ({}));
        if (id !== requestId.current) return;
        if (!res.ok) {
          setError(typeof data.detail === "string" ? data.detail : data.error || T.t("pc.failed"));
          setP(null); // never leave another day's Panchang under the error
          return;
        }
        setP(data as Panchang);
      })
      .catch((e) => {
        if (id !== requestId.current) return;
        setError(String(e));
        setP(null);
      })
      .finally(() => id === requestId.current && setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [place?.latitude, place?.longitude, place?.label, tz, date]);

  async function downloadPdf() {
    if (!p) return;
    setPdfLoading(true);
    try {
      const res = await fetch(appPath("/api/export-panchang-pdf"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ panchang: { ...p, meta: { ...p.meta, lang: T.lang } } }),
      });
      if (!res.ok) throw new Error(T.t("pc.failed"));
      const blob = await res.blob();
      const cd = res.headers.get("Content-Disposition") || "";
      const m = /filename\*=UTF-8''([^;]+)/.exec(cd) || /filename="([^"]+)"/.exec(cd);
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = m ? decodeURIComponent(m[1]) : "panchang.pdf";
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) {
      setError(String(e instanceof Error ? e.message : e));
    } finally {
      setPdfLoading(false);
    }
  }

  return (
    <div className="space-y-5" data-testid="panchang-view">
      <section className="card space-y-4 p-5">
        <p className="text-sm leading-relaxed text-indigo-ink/70">{T.t("pc.intro")}</p>
        <div className="grid gap-4 md:grid-cols-[2fr_1fr]">
          <div>
            <label className="label">{T.t("pc.place")}</label>
            <PlaceSearch value={place} onChange={(pl) => { setPlace(pl); setPlaceFromChart(false); }} />
            {place && (
              <p className="mt-1.5 text-[11px] text-indigo-ink/55">
                {placeFromChart && <span className="mr-1 rounded bg-gold/10 px-1.5 py-0.5 text-gold">{T.t("pc.chartPlace")}</span>}
                {place.latitude.toFixed(4)}, {place.longitude.toFixed(4)} · {formatOffset(tz)}
                {place.timezone && ` (${place.timezone})`}
              </p>
            )}
          </div>
          <div>
            <label className="label" htmlFor="pc-date">{T.t("pc.date")}</label>
            <div className="flex items-center gap-1">
              <button type="button" className="btn-ghost px-2" onClick={() => pickDate(shiftDate(date, -1))} aria-label={T.t("pc.prevDay")}>
                <ChevronLeft size={16} />
              </button>
              <input id="pc-date" type="date" className="input" value={date} onChange={(e) => e.target.value && pickDate(e.target.value)} data-testid="pc-date" />
              <button type="button" className="btn-ghost px-2" onClick={() => pickDate(shiftDate(date, 1))} aria-label={T.t("pc.nextDay")}>
                <ChevronRight size={16} />
              </button>
            </div>
            <button type="button" className="mt-1.5 text-xs text-gold hover:underline" onClick={() => pickDate(placeNow(place ? tz : -new Date().getTimezoneOffset() / 60).date)}>
              {T.t("pc.today")}
            </button>
          </div>
        </div>
      </section>

      <nav className="flex gap-2 border-b border-gold-pale/70" aria-label={T.t("pc.mode")}>
        {(["day", "muhurta"] as const).map((k) => (
          <button
            key={k}
            type="button"
            onClick={() => setTab(k)}
            aria-pressed={tab === k}
            className={`-mb-px border-b-2 px-3 py-2 text-sm ${tab === k ? "border-gold text-indigo-night" : "border-transparent text-indigo-ink/60 hover:text-indigo-night"}`}
          >
            {T.t(k === "day" ? "pc.tabDay" : "pc.tabMuhurta")}
          </button>
        ))}
      </nav>

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-saffron/30 bg-saffron/10 px-4 py-3 text-sm text-saffron">
          <AlertCircle size={16} className="mt-0.5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {!place && <p className="text-center text-sm text-indigo-ink/60">{T.t("pc.choosePlace")}</p>}

      <div className={tab === "day" ? "" : "hidden"}>
        {place && !p && loading && (
          <p className="flex items-center justify-center gap-2 text-sm text-indigo-ink/60"><Loader2 size={15} className="animate-spin" /> {T.t("pc.loading")}</p>
        )}
        {place && p && <DayView p={p} T={T} loading={loading} pdfLoading={pdfLoading} onPdf={downloadPdf} />}
      </div>

      <div className={tab === "muhurta" ? "" : "hidden"}>
        {place && (
          <MuhurtaFinder place={place} tzFor={(d) => offsetFor(place, d)} defaultStart={date}
                         natal={natal} onBusy={setMuBusy} />
        )}
      </div>
    </div>
  );
}

function Until({ iso, day, T }: { iso: string; day: string; T: Translator }) {
  return (
    <span className="text-indigo-ink/55">
      {" "}— {T.t("pc.until", { time: hm(iso) })}
      {isNextDay(iso, day) && <sup className="ml-0.5 text-[10px] text-gold" title={T.t("pc.nextDayMark")}>+1</sup>}
    </span>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="grid grid-cols-[8rem_1fr] gap-2 border-b border-gold-pale/40 py-2 text-sm last:border-0">
      <dt className="text-indigo-ink/55">{label}</dt>
      <dd className="text-indigo-night">{children}</dd>
    </div>
  );
}

function Span({ s, now }: { s: TimeSpan; now: boolean }) {
  return <span className={now ? "font-semibold text-indigo-night" : ""}>{hm(s.start)}–{hm(s.end)}</span>;
}

function DayView({ p, T, loading, pdfLoading, onPdf }: { p: Panchang; T: Translator; loading: boolean; pdfLoading: boolean; onPdf: () => void }) {
  const day = p.date;
  const nowIso = placeNow(p.tz_offset_hours).iso;
  const isNow = (s: TimeSpan) => s.start <= nowIso && nowIso < s.end;
  const NowBadge = ({ on }: { on: boolean }) =>
    on ? <span className="ml-2 rounded-full bg-indigo-night px-1.5 py-0.5 text-[10px] text-white">{T.t("pc.now")}</span> : null;
  const per = p.periods;
  const lines = <T extends { end: string }>(rows: T[], label: (r: T) => React.ReactNode) =>
    rows.map((r, i) => (
      <div key={i}>{label(r)}<Until iso={r.end} day={day} T={T} /></div>
    ));

  return (
    <div className={`space-y-5 transition-opacity ${loading ? "opacity-60" : ""}`}>
      <section className="card flex flex-wrap items-center justify-between gap-3 p-5">
        <div>
          <h2 className="flex items-center gap-2 font-serif text-xl text-indigo-night" data-testid="pc-heading">
            <CalendarDays size={18} className="text-gold" />
            {T.term("weekday", p.weekday)}, {T.date(`${day}T00:00:00Z`, { long: true, utc: true })}
          </h2>
          <p className="mt-1 text-xs text-indigo-ink/60">
            {p.meta.place} · {T.t("pc.samvat", { vikram: p.samvat.vikram, shaka: p.samvat.shaka })} · {T.t("pc.weekdayLord", { planet: T.term("planet", p.weekday_lord) })}
          </p>
        </div>
        <button type="button" onClick={onPdf} disabled={pdfLoading} className="btn-ghost no-print" data-testid="pc-pdf">
          {pdfLoading ? <Loader2 size={14} className="animate-spin" /> : <FileDown size={14} />} {T.t("pc.pdf")}
        </button>
      </section>

      <div className="grid gap-5 md:grid-cols-2">
        <section className="card p-5">
          <h3 className="mb-2 font-serif text-lg text-indigo-night">{T.t("pc.limbs")}</h3>
          <dl data-testid="pc-limbs">
            <Row label={T.t("pc.tithi")}>{lines(p.tithi, (r) => `${T.term("paksha", r.paksha)} ${T.term("tithi", r.name)}`)}</Row>
            <Row label={T.t("pc.vara")}>{T.term("weekday", p.weekday)}</Row>
            <Row label={T.t("pc.nakshatra")}>
              {lines(p.nakshatra, (r) => <>{T.term("nakshatra", r.name)}{r.pada ? <span className="text-indigo-ink/55"> ({T.t("pc.pada", { n: r.pada })})</span> : null}</>)}
            </Row>
            <Row label={T.t("pc.yoga")}>{lines(p.yoga, (r) => T.term("panchang_yoga", r.name))}</Row>
            <Row label={T.t("pc.karana")}>{lines(p.karana, (r) => T.term("karana", r.name))}</Row>
          </dl>
        </section>

        <section className="card p-5">
          <h3 className="mb-2 font-serif text-lg text-indigo-night">{T.t("pc.sunMoon")}</h3>
          <dl>
            <Row label={T.t("pc.sunrise")}><Sunrise size={13} className="mr-1 inline text-gold" />{hm(p.sunrise)}</Row>
            <Row label={T.t("pc.sunset")}><Sunset size={13} className="mr-1 inline text-gold" />{hm(p.sunset)}</Row>
            <Row label={T.t("pc.moonrise")}><Moon size={13} className="mr-1 inline text-indigo-ink/50" />{p.moonrise ? hm(p.moonrise) : T.t("pc.none")}</Row>
            <Row label={T.t("pc.moonset")}>{p.moonset ? hm(p.moonset) : T.t("pc.none")}</Row>
            <Row label={T.t("pc.sunSign")}><Sun size={13} className="mr-1 inline text-gold" />{T.term("sign", p.sun_sign)}</Row>
            <Row label={T.t("pc.moonSign")}>{lines(p.moon_sign, (r) => T.term("sign", r.sign))}</Row>
            <Row label={T.t("pc.month")}>
              {T.t("pc.amanta", { month: T.term("lunar_month", p.lunar_month.amanta) })}
              <br />
              {T.t("pc.purnimanta", { month: T.term("lunar_month", p.lunar_month.purnimanta) })}
              {p.lunar_month.adhika && <span className="ml-1 rounded bg-gold/10 px-1.5 text-xs text-gold">{T.t("pc.adhika")}</span>}
            </Row>
          </dl>
        </section>
      </div>

      <section className="card p-5" data-testid="pc-periods">
        <h3 className="mb-3 font-serif text-lg text-indigo-night">{T.t("pc.periods")}</h3>
        <div className="grid gap-5 md:grid-cols-2">
          <div>
            <h4 className="mb-1 text-xs font-medium uppercase tracking-wide text-rose-700">{T.t("pc.avoid")}</h4>
            <dl>
              {([["pc.rahuKaal", per.rahu_kaal], ["pc.yamaganda", per.yamaganda], ["pc.gulika", per.gulika]] as const).map(([k, s]) => (
                <Row key={k} label={T.t(k)}><Span s={s} now={isNow(s)} /><NowBadge on={isNow(s)} /></Row>
              ))}
              <Row label={T.t("pc.durmuhurta")}>
                {per.durmuhurta.map((s, i) => (
                  <span key={i}>{i > 0 && ", "}<Span s={s} now={isNow(s)} /><NowBadge on={isNow(s)} /></span>
                ))}
              </Row>
            </dl>
          </div>
          <div>
            <h4 className="mb-1 text-xs font-medium uppercase tracking-wide text-emerald-700">{T.t("pc.favourable")}</h4>
            <dl>
              <Row label={T.t("pc.abhijit")}>
                {per.abhijit ? <><Span s={per.abhijit} now={isNow(per.abhijit)} /><NowBadge on={isNow(per.abhijit)} /></> : T.t("pc.noAbhijit")}
              </Row>
            </dl>
          </div>
        </div>
      </section>

      <section className="card p-5" data-testid="pc-choghadiya">
        <h3 className="mb-3 font-serif text-lg text-indigo-night">{T.t("pc.choghadiya")}</h3>
        <div className="grid gap-5 md:grid-cols-2">
          {(["day", "night"] as const).map((half) => (
            <ChogList key={half} title={T.t(half === "day" ? "pc.day" : "pc.night")} rows={p.choghadiya[half]} nowIso={nowIso} T={T} />
          ))}
        </div>
      </section>

      <section className="card p-5">
        <details>
          <summary className="cursor-pointer font-serif text-lg text-indigo-night">{T.t("pc.hora")}</summary>
          <div className="mt-3 grid grid-cols-2 gap-1.5 text-sm sm:grid-cols-3 md:grid-cols-4">
            {p.hora.map((h, i) => (
              <div key={i} className={`rounded-lg border px-2 py-1 ${isNow(h) ? "border-indigo-night bg-indigo-night text-white" : "border-gold-pale/60"}`}>
                <span className="text-xs opacity-70">{hm(h.start)}–{hm(h.end)}</span> {T.term("planet", h.lord)}
              </div>
            ))}
          </div>
        </details>
      </section>

      <p className="text-center text-[11px] text-indigo-ink/50">{T.t("pc.utc", { tz: formatOffset(p.tz_offset_hours) })}</p>
    </div>
  );
}

function ChogList({ title, rows, nowIso, T }: { title: string; rows: Choghadiya[]; nowIso: string; T: Translator }) {
  const cur = activeIndex(rows, nowIso);
  return (
    <div>
      <h4 className="mb-1.5 text-xs font-medium uppercase tracking-wide text-indigo-ink/55">{title}</h4>
      <ul className="space-y-1">
        {rows.map((c, i) => (
          <li key={i} className={`flex items-center justify-between rounded-lg border px-3 py-1.5 text-sm ${QUALITY_STYLE[c.quality] ?? QUALITY_STYLE.neutral} ${i === cur ? "ring-2 ring-indigo-night/60" : ""}`}>
            <span>{hm(c.start)}–{hm(c.end)}</span>
            <span>
              {T.term("choghadiya", c.name)} <span className="text-xs opacity-70">· {T.t(`pc.q.${c.quality}` as "pc.q.good")}</span>
              {i === cur && <span className="ml-2 rounded-full bg-indigo-night px-1.5 py-0.5 text-[10px] text-white">{T.t("pc.now")}</span>}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
