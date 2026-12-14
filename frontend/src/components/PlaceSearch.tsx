"use client";

import { appPath } from "@/lib/appPath";


import { useEffect, useRef, useState } from "react";
import { MapPin, Loader2, Search } from "lucide-react";
import { useT } from "@/i18n";

export interface Place {
  label: string;
  latitude: number;
  longitude: number;
  /** IANA zone; empty when unknown (the caller then falls back to a fixed offset). */
  timezone: string;
}

/** A compact place autocomplete over /api/geocode. */
export default function PlaceSearch({ value, onChange }: { value: Place | null; onChange: (p: Place) => void }) {
  const T = useT();
  const [query, setQuery] = useState(value?.label ?? "");
  const [results, setResults] = useState<Place[]>([]);
  const [open, setOpen] = useState(false);
  const [searching, setSearching] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => setQuery(value?.label ?? ""), [value]);

  useEffect(() => {
    if (value && query === value.label) return;
    if (query.trim().length < 2) return setResults([]);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(async () => {
      setSearching(true);
      try {
        const res = await fetch(appPath(`/api/geocode?q=${encodeURIComponent(query)}`));
        const data = await res.json();
        setResults(data.results ?? []);
        setOpen(true);
      } catch {
        setResults([]);
      } finally {
        setSearching(false);
      }
    }, 350);
    return () => {
      if (timer.current) clearTimeout(timer.current);
    };
  }, [query, value]);

  return (
    <div className="relative">
      <div className="relative">
        <MapPin size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-gold" />
        <input
          className="input pl-9"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onFocus={() => results.length && setOpen(true)}
          placeholder={T.t("pc.placePlaceholder")}
          aria-label={T.t("pc.place")}
          autoComplete="off"
          data-testid="pc-place"
        />
        {searching ? (
          <Loader2 size={15} className="absolute right-3 top-1/2 -translate-y-1/2 animate-spin text-indigo-ink/40" />
        ) : (
          <Search size={15} className="absolute right-3 top-1/2 -translate-y-1/2 text-indigo-ink/30" />
        )}
      </div>
      {open && results.length > 0 && (
        <ul className="absolute z-30 mt-1 max-h-60 w-full overflow-auto rounded-lg border border-gold-pale bg-white shadow-card">
          {results.map((r, i) => (
            <li key={i}>
              <button
                type="button"
                onClick={() => {
                  setOpen(false);
                  setResults([]);
                  onChange(r);
                }}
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
    </div>
  );
}
