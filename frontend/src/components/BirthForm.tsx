"use client";

import { useEffect, useRef, useState } from "react";
import { MapPin, ChevronDown, Settings2, Sparkles, Loader2, Search } from "lucide-react";
import type { BirthInput } from "@/lib/types";
import { offsetHoursFor, formatOffset } from "@/lib/timezone";

interface GeoResult {
  label: string;
  latitude: number;
  longitude: number;
  timezone: string;
}

const AYANAMSAS = [
  { id: "lahiri", label: "Lahiri / Chitrapaksha (default)" },
  { id: "raman", label: "B. V. Raman" },
  { id: "krishnamurti", label: "Krishnamurti (KP)" },
  { id: "true_chitra", label: "True Chitrapaksha" },
  { id: "yukteshwar", label: "Sri Yukteshwar" },
  { id: "fagan_bradley", label: "Fagan–Bradley" },
];

export default function BirthForm({
  onSubmit,
  loading,
}: {
  onSubmit: (input: BirthInput) => void;
  loading: boolean;
}) {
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
        const res = await fetch(`/api/geocode?q=${encodeURIComponent(placeQuery)}`);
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

  function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    if (!date) return setError("Please enter the date of birth.");
    if (!place) return setError("Please search and select the place of birth.");
    const [y, mo, d] = date.split("-").map(Number);
    const h = to24h();
    const offset = tzOffset ?? 0;

    onSubmit({
      name: name.trim(),
      year: y,
      month: mo,
      day: d,
      hour: h,
      minute: Number(minute) || 0,
      second: Number(second) || 0,
      tz_offset_hours: offset,
      latitude: place.latitude,
      longitude: place.longitude,
      place_label: place.label,
      ayanamsa,
      node_type: nodeType,
      vargas: ["D1", "D2", "D4", "D7", "D9", "D10", "D24"],
      chart_style: chartStyle,
    });
  }

  return (
    <form onSubmit={submit} className="card p-6 md:p-7">
      <h2 className="mb-1 font-serif text-xl text-indigo-night">Birth Details</h2>
      <p className="mb-5 text-sm text-indigo-ink/60">
        Enter the exact birth data. Accuracy of time and place directly affects the Lagna and
        Dasha timing.
      </p>

      <div className="space-y-4">
        {/* Name */}
        <div>
          <label className="label">Full name</label>
          <input
            className="input"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Arjuna Sharma"
          />
        </div>

        {/* Date + time */}
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label">Date of birth</label>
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
              <label className="label mb-0">Time of birth</label>
              <button
                type="button"
                onClick={() => setUse24h((v) => !v)}
                className="text-[11px] font-medium text-gold hover:underline"
              >
                {use24h ? "24-hour" : "12-hour"} ▸ switch
              </button>
            </div>
            <div className="flex items-center gap-1">
              <input
                className="input text-center"
                inputMode="numeric"
                value={hour}
                onChange={(e) => setHour(e.target.value.replace(/\D/g, "").slice(0, 2))}
                placeholder="HH"
              />
              <span className="text-indigo-ink/40">:</span>
              <input
                className="input text-center"
                inputMode="numeric"
                value={minute}
                onChange={(e) => setMinute(e.target.value.replace(/\D/g, "").slice(0, 2))}
                placeholder="MM"
              />
              <span className="text-indigo-ink/40">:</span>
              <input
                className="input text-center"
                inputMode="numeric"
                value={second}
                onChange={(e) => setSecond(e.target.value.replace(/\D/g, "").slice(0, 2))}
                placeholder="SS"
              />
              {!use24h && (
                <select
                  className="input w-20"
                  value={ampm}
                  onChange={(e) => setAmpm(e.target.value as "AM" | "PM")}
                >
                  <option>AM</option>
                  <option>PM</option>
                </select>
              )}
            </div>
          </div>
        </div>

        {/* Place autocomplete */}
        <div className="relative">
          <label className="label">Place of birth</label>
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
              placeholder="Search city, e.g. New Delhi"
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
              Lat {place.latitude.toFixed(4)}, Lon {place.longitude.toFixed(4)}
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
            Advanced settings
            <ChevronDown
              size={16}
              className={`ml-auto transition-transform ${advancedOpen ? "rotate-180" : ""}`}
            />
          </button>
          {advancedOpen && (
            <div className="grid gap-4 border-t border-gold-pale/60 p-4 sm:grid-cols-2">
              <div>
                <label className="label">Ayanamsa</label>
                <select className="input" value={ayanamsa} onChange={(e) => setAyanamsa(e.target.value)}>
                  {AYANAMSAS.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.label}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="label">Chart style</label>
                <select
                  className="input"
                  value={chartStyle}
                  onChange={(e) => setChartStyle(e.target.value as "north" | "south")}
                >
                  <option value="north">North Indian (Diamond)</option>
                  <option value="south">South Indian (Square)</option>
                </select>
              </div>
              <div>
                <label className="label">Lunar nodes</label>
                <select
                  className="input"
                  value={nodeType}
                  onChange={(e) => setNodeType(e.target.value as "true" | "mean")}
                >
                  <option value="true">True Node (Rahu/Ketu)</option>
                  <option value="mean">Mean Node</option>
                </select>
              </div>
              <div>
                <label className="label">UTC offset (hours)</label>
                <input
                  className="input"
                  type="number"
                  step="0.25"
                  value={tzOffset ?? ""}
                  onChange={(e) => {
                    setTzTouched(true);
                    setTzOffset(e.target.value === "" ? null : Number(e.target.value));
                  }}
                  placeholder="auto from place"
                />
                <p className="mt-1 text-[11px] text-indigo-ink/45">
                  Auto-resolved (incl. historical DST). Override if you have a verified offset.
                </p>
              </div>
            </div>
          )}
        </div>

        {error && (
          <p className="rounded-lg border border-saffron/30 bg-saffron/10 px-3 py-2 text-sm text-saffron">
            {error}
          </p>
        )}

        <button type="submit" className="btn-primary w-full" disabled={loading}>
          {loading ? (
            <>
              <Loader2 size={16} className="animate-spin" /> Casting the chart…
            </>
          ) : (
            <>
              <Sparkles size={16} /> Generate Kundali
            </>
          )}
        </button>
      </div>
    </form>
  );
}
