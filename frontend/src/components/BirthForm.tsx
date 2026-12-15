"use client";

import { appPath } from "@/lib/appPath";


import { useEffect, useRef, useState } from "react";
import { MapPin, ChevronDown, Settings2, Sparkles, Loader2, Search, Download, Upload } from "lucide-react";
import type { BirthInput } from "@/lib/types";
import { offsetHoursFor, formatOffset } from "@/lib/timezone";
import { useT } from "@/i18n";
import { buildBirthFile, parseBirthFile, birthFileName } from "@/lib/birthFile";

interface GeoResult {
  label: string;
  latitude: number;
  longitude: number;
  timezone: string;
}

const AYANAMSAS = [
  { id: "lahiri", label: "form.ayanamsaLahiri" },
  { id: "raman", label: "form.ayanamsaRaman" },
  { id: "krishnamurti", label: "form.ayanamsaKrishnamurti" },
  { id: "true_chitra", label: "form.ayanamsaTrueChitra" },
  { id: "yukteshwar", label: "form.ayanamsaYukteshwar" },
  { id: "fagan_bradley", label: "form.ayanamsaFaganBradley" },
] as const;

export default function BirthForm({
  onSubmit,
  loading,
  title,
  onChange,
}: {
  onSubmit?: (input: BirthInput) => void;
  loading: boolean;
  /** Heading override, e.g. "Bride" on the matching screen. */
  title?: string;
  /** Embedded mode: no Generate button; reports the current input (null while incomplete). */
  onChange?: (input: BirthInput | null) => void;
}) {
  const embedded = !!onChange;
  const T = useT();
  const [name, setName] = useState("");
  const [date, setDate] = useState(""); // yyyy-mm-dd
  const [use24h, setUse24h] = useState(true);
  const [hour, setHour] = useState("12");
  const [minute, setMinute] = useState("00");
  const [second, setSecond] = useState("00");
  const [ampm, setAmpm] = useState<"AM" | "PM">("AM");

  const [placeQuery, setPlaceQuery] = useState("");
  const [results, setResults] = useState<GeoResult[]>([]);
  const [showResults, setShowResults] = useState(false);
  const [searching, setSearching] = useState(false);
  const [place, setPlace] = useState<GeoResult | null>(null);

  const [ayanamsa, setAyanamsa] = useState("lahiri");
  const [nodeType, setNodeType] = useState<"true" | "mean">("true");
  const [chartStyle, setChartStyle] = useState<"north" | "south">("north");
  const [tzOffset, setTzOffset] = useState<number | null>(null);
  const [tzTouched, setTzTouched] = useState(false);
  const [advancedOpen, setAdvancedOpen] = useState(false);

  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const fileInput = useRef<HTMLInputElement>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Debounced geocode search
  useEffect(() => {
    if (place && placeQuery === place.label) return;
    if (placeQuery.trim().length < 2) {
      setResults([]);
      return;
    }
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(async () => {
      setSearching(true);
      try {
        const res = await fetch(appPath(`/api/geocode?q=${encodeURIComponent(placeQuery)}`));
        const data = await res.json();
        setResults(data.results ?? []);
        setShowResults(true);
      } catch {
        setResults([]);
      } finally {
        setSearching(false);
      }
    }, 350);
    return () => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
  }, [placeQuery, place]);

  // Auto-compute tz offset when place or date changes (unless user overrode it)
  useEffect(() => {
    if (!place?.timezone || !date) return;
    if (tzTouched) return;
    const [y, mo, d] = date.split("-").map(Number);
    const h = to24h();
    const off = offsetHoursFor(place.timezone, y, mo, d, h, Number(minute) || 0);
    setTzOffset(off);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [place, date, hour, minute, ampm, use24h, tzTouched]);

  function to24h(): number {
    let h = parseInt(hour || "0", 10);
    if (!use24h) {
      h = h % 12;
      if (ampm === "PM") h += 12;
    }
    return h;
  }

  function selectPlace(r: GeoResult) {
    setPlace(r);
    setPlaceQuery(r.label);
    setShowResults(false);
    setTzTouched(false);
  }

  /** The form as a request, or null while date, place or time is missing/invalid. */
  function currentInput(): BirthInput | null {
    if (!date || !place) return null;
    const [y, mo, d] = date.split("-").map(Number);
    const h = to24h();
    const mi = Number(minute || "0");
    const se = Number(second || "0");
    if (!(h >= 0 && h <= 23 && mi >= 0 && mi <= 59 && se >= 0 && se <= 59)) return null;
    return {
      name: name.trim(),
      year: y,
      month: mo,
      day: d,
      hour: h,
      minute: mi,
      second: se,
      tz_offset_hours: tzOffset ?? 0,
      ...(place.timezone ? { timezone: place.timezone } : {}),
      latitude: place.latitude,
      longitude: place.longitude,
      place_label: place.label,
      ayanamsa,
      node_type: nodeType,
      vargas: ["D1", "D2", "D4", "D7", "D9", "D10", "D24"],
      chart_style: chartStyle,
    };
  }

  useEffect(() => {
    onChange?.(currentInput());
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [name, date, hour, minute, second, ampm, use24h, place, tzOffset, ayanamsa, nodeType, chartStyle]);

  function saveDetails() {
    setError("");
    setNotice("");
    if (!date) return setError(T.t("form.errorDateRequired"));
    if (!place) return setError(T.t("form.errorPlaceRequired"));
    const h = to24h();
    const mi = Number(minute || "0");
    const se = Number(second || "0");
    if (!(h >= 0 && h <= 23 && mi >= 0 && mi <= 59 && se >= 0 && se <= 59))
      return setError(T.t("form.errorTime"));
    const file = buildBirthFile({
      name: name.trim(),
      date,
      hour: h,
      minute: mi,
      second: se,
      place: { label: place.label, latitude: place.latitude, longitude: place.longitude, timezone: place.timezone || "" },
      tz_offset_hours: tzOffset,
      tz_manual: tzTouched,
      ayanamsa,
      node_type: nodeType,
      chart_style: chartStyle,
    });
    const url = URL.createObjectURL(new Blob([JSON.stringify(file, null, 2)], { type: "application/json" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = birthFileName(file.name);
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  async function loadDetails(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    e.target.value = ""; // allow loading the same file again
    if (!f) return;
    setError("");
    setNotice("");
    const data = f.size <= 100_000 ? parseBirthFile(await f.text()) : null;
    if (!data) return setError(T.t("form.loadError"));
    const pad = (n: number) => String(n).padStart(2, "0");
    setName(data.name);
    setDate(data.date);
    setUse24h(true);
    setHour(pad(data.hour));
    setMinute(pad(data.minute));
    setSecond(pad(data.second));
    setPlace(data.place);
    setPlaceQuery(data.place.label);
    setResults([]);
    setShowResults(false);
    setTzOffset(data.tz_offset_hours);
    setTzTouched(data.tz_manual);
    setAyanamsa(data.ayanamsa);
    setNodeType(data.node_type);
    setChartStyle(data.chart_style);
    setNotice(T.t("form.loaded"));
  }

  function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setNotice("");
    if (!date) return setError(T.t("form.errorDateRequired"));
    if (!place) return setError(T.t("form.errorPlaceRequired"));
    const input = currentInput();
    if (!input) return setError(T.t("form.errorTime"));
    onSubmit?.(input);
  }

  return (
    <form onSubmit={submit} className="card p-6 md:p-7">
      <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
        <h2 className="font-serif text-xl text-indigo-night">{title ?? T.t("form.title")}</h2>
        <div className="flex gap-3">
          <button
            type="button"
            onClick={saveDetails}
            className="inline-flex items-center gap-1 text-xs font-medium text-gold hover:underline"
          >
            <Download size={13} /> {T.t("form.saveDetails")}
          </button>
          <button
            type="button"
            onClick={() => fileInput.current?.click()}
            className="inline-flex items-center gap-1 text-xs font-medium text-gold hover:underline"
          >
            <Upload size={13} /> {T.t("form.loadDetails")}
          </button>
          <input
            ref={fileInput}
            type="file"
            accept=".json,application/json"
            className="hidden"
            onChange={loadDetails}
            data-testid="load-details-input"
          />
        </div>
      </div>
      {!embedded && (
        <p className="mb-5 text-sm text-indigo-ink/60">
          {T.t("form.intro")}
        </p>
      )}
      {embedded && <div className="mb-4" />}

      <div className="space-y-4">
        {/* Name */}
        <div>
          <label className="label">{T.t("form.fullName")}</label>
          <input
            className="input"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder={T.t("form.namePlaceholder")}
          />
        </div>

        {/* Date + time */}
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label">{T.t("form.dateOfBirth")}</label>
            <input
              type="date"
              className="input"
              value={date}
              min="0001-01-01"
              max="2099-12-31"
              onChange={(e) => setDate(e.target.value)}
            />
          </div>
          <div>
            <div className="mb-1 flex items-center justify-between">
              <label className="label mb-0">{T.t("form.timeOfBirth")}</label>
              <button
                type="button"
                onClick={() => setUse24h((v) => !v)}
                className="text-[11px] font-medium text-gold hover:underline"
              >
                {use24h ? T.t("form.hour24") : T.t("form.hour12")} {T.t("form.switchFormat")}
              </button>
            </div>
            <div className="flex items-center gap-1">
              <input
                className="input text-center"
                inputMode="numeric"
                value={hour}
                onChange={(e) => setHour(e.target.value.replace(/\D/g, "").slice(0, 2))}
                placeholder={T.t("form.hh")}
              />
              <span className="text-indigo-ink/40">:</span>
              <input
                className="input text-center"
                inputMode="numeric"
                value={minute}
                onChange={(e) => setMinute(e.target.value.replace(/\D/g, "").slice(0, 2))}
                placeholder={T.t("form.mm")}
              />
              <span className="text-indigo-ink/40">:</span>
              <input
                className="input text-center"
                inputMode="numeric"
                value={second}
                onChange={(e) => setSecond(e.target.value.replace(/\D/g, "").slice(0, 2))}
                placeholder={T.t("form.ss")}
              />
              {!use24h && (
                <select
                  className="input w-20"
                  value={ampm}
                  onChange={(e) => setAmpm(e.target.value as "AM" | "PM")}
                >
                  <option value="AM">{T.t("form.am")}</option>
                  <option value="PM">{T.t("form.pm")}</option>
                </select>
              )}
            </div>
          </div>
        </div>

        {/* Place autocomplete */}
        <div className="relative">
          <label className="label">{T.t("form.placeOfBirth")}</label>
          <div className="relative">
            <MapPin size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-gold" />
            <input
              className="input pl-9"
              value={placeQuery}
              onChange={(e) => {
                setPlaceQuery(e.target.value);
                setPlace(null);
              }}
              onFocus={() => results.length && setShowResults(true)}
              placeholder={T.t("form.placePlaceholder")}
              autoComplete="off"
            />
            {searching ? (
              <Loader2 size={15} className="absolute right-3 top-1/2 -translate-y-1/2 animate-spin text-indigo-ink/40" />
            ) : (
              <Search size={15} className="absolute right-3 top-1/2 -translate-y-1/2 text-indigo-ink/30" />
            )}
          </div>
          {showResults && results.length > 0 && (
            <ul className="absolute z-30 mt-1 max-h-60 w-full overflow-auto rounded-lg border border-gold-pale bg-white shadow-card">
              {results.map((r, i) => (
                <li key={i}>
                  <button
                    type="button"
                    onClick={() => selectPlace(r)}
                    className="flex w-full items-start gap-2 px-3 py-2 text-left text-sm hover:bg-ivory-100"
                  >
                    <MapPin size={14} className="mt-0.5 shrink-0 text-gold" />
                    <span>
                      <span className="text-indigo-night">{r.label}</span>
                      <span className="block text-[11px] text-indigo-ink/50">
                        {r.latitude.toFixed(4)}, {r.longitude.toFixed(4)}
                        {r.timezone ? ` · ${r.timezone}` : ""}
                      </span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
          {place && (
            <p className="mt-1.5 text-[11px] text-indigo-ink/55">
              {T.t("form.latLon", { lat: place.latitude.toFixed(4), lon: place.longitude.toFixed(4) })}
              {tzOffset !== null && ` · ${formatOffset(tzOffset)}`}
              {place.timezone && ` (${place.timezone})`}
            </p>
          )}
        </div>

        {/* Advanced settings */}
        <div className="rounded-xl border border-gold-pale/70 bg-ivory-100/40">
          <button
            type="button"
            onClick={() => setAdvancedOpen((v) => !v)}
            className="flex w-full items-center gap-2 px-4 py-3 text-sm font-medium text-indigo-ink"
          >
            <Settings2 size={15} className="text-gold" />
            {T.t("form.advancedSettings")}
            <ChevronDown
              size={16}
              className={`ml-auto transition-transform ${advancedOpen ? "rotate-180" : ""}`}
            />
          </button>
          {advancedOpen && (
            <div className="grid gap-4 border-t border-gold-pale/60 p-4 sm:grid-cols-2">
              <div>
                <label className="label">{T.t("form.ayanamsa")}</label>
                <select className="input" value={ayanamsa} onChange={(e) => setAyanamsa(e.target.value)}>
                  {AYANAMSAS.map((a) => (
                    <option key={a.id} value={a.id}>
                      {T.t(a.label)}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="label">{T.t("form.chartStyle")}</label>
                <select
                  className="input"
                  value={chartStyle}
                  onChange={(e) => setChartStyle(e.target.value as "north" | "south")}
                >
                  <option value="north">{T.t("form.chartNorth")}</option>
                  <option value="south">{T.t("form.chartSouth")}</option>
                </select>
              </div>
              <div>
                <label className="label">{T.t("form.lunarNodes")}</label>
                <select
                  className="input"
                  value={nodeType}
                  onChange={(e) => setNodeType(e.target.value as "true" | "mean")}
                >
                  <option value="true">{T.t("form.trueNode")}</option>
                  <option value="mean">{T.t("form.meanNode")}</option>
                </select>
              </div>
              <div>
                <label className="label">{T.t("form.utcOffset")}</label>
                <input
                  className="input"
                  type="number"
                  step="0.25"
                  value={tzOffset ?? ""}
                  onChange={(e) => {
                    setTzTouched(true);
                    setTzOffset(e.target.value === "" ? null : Number(e.target.value));
                  }}
                  placeholder={T.t("form.utcOffsetPlaceholder")}
                />
                <p className="mt-1 text-[11px] text-indigo-ink/45">
                  {T.t("form.utcOffsetHint")}
                </p>
              </div>
            </div>
          )}
        </div>

        {notice && !error && (
          <p className="rounded-lg border border-gold-pale bg-ivory-100 px-3 py-2 text-sm text-indigo-ink">
            {notice}
          </p>
        )}

        {error && (
          <p className="rounded-lg border border-saffron/30 bg-saffron/10 px-3 py-2 text-sm text-saffron">
            {error}
          </p>
        )}

        {!embedded && (
        <button type="submit" className="btn-primary w-full" disabled={loading}>
          {loading ? (
            <>
              <Loader2 size={16} className="animate-spin" /> {T.t("form.casting")}
            </>
          ) : (
            <>
              <Sparkles size={16} /> {T.t("form.generate")}
            </>
          )}
        </button>
        )}
      </div>
    </form>
  );
}
