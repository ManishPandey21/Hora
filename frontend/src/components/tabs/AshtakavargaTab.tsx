"use client";

import { useState } from "react";
import { Info } from "lucide-react";
import type { Kundali } from "@/lib/types";
import { PLANET_COLOR } from "@/lib/astro";

const SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"];
const CONTRIB = [...SEVEN, "Lagna"];
const SIGN_ABBR = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"];

type Mode = "raw" | "trikona" | "ekadhipatya";

const th = "border-b border-gold-pale/70 px-2 py-2 text-center text-[10px] font-semibold uppercase tracking-wide text-indigo-ink/55";
const td = "px-2 py-1.5 text-center tabular-nums";

/** BAV cell shading: 5+ bindus strong, 0-2 weak (out of 8). */
function bavTone(n: number, mode: Mode) {
  if (mode !== "raw") return n === 0 ? "text-indigo-ink/30" : "text-indigo-night";
  if (n >= 5) return "bg-emerald-50 font-semibold text-emerald-700";
  if (n <= 2) return "bg-orange-50 text-saffron";
  return "text-indigo-ink/80";
}

/** SAV shading: 28+ favourable, below 25 weak (average is 28). */
function savTone(n: number) {
  if (n >= 28) return "bg-emerald-100 font-bold text-emerald-800";
  if (n < 25) return "bg-orange-100 font-bold text-saffron";
  return "font-bold text-indigo-night";
}

function PlanetName({ p }: { p: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 font-medium text-indigo-night">
      <span className="h-2 w-2 rounded-full" style={{ backgroundColor: PLANET_COLOR[p] ?? "#1e1b4b" }} />
      {p}
    </span>
  );
}

export default function AshtakavargaTab({ k }: { k: Kundali }) {
  const av = k.ashtakavarga;
  const [mode, setMode] = useState<Mode>("raw");
  const [prastara, setPrastara] = useState<string>("Sun");
  if (!av) {
    return <div className="card p-6 text-sm text-indigo-ink/60">Ashtakavarga data is not available for this chart.</div>;
  }
  const houseSign = (h: number) => (av.lagna_sign + h) % 12;
  const occupants: Record<number, string[]> = {};
  k.planets.forEach((p) => {
    (occupants[p.sign_index] ??= []).push(p.name.slice(0, 2));
  });

  const row = (p: string): number[] => {
    const b = av.bav[p];
    const bySign = mode === "raw" ? b.by_sign : mode === "trikona" ? b.trikona_shodhita : b.ekadhipatya_shodhita;
    return Array.from({ length: 12 }, (_, h) => bySign[houseSign(h)]);
  };

  const pr = av.bav[prastara];

  return (
    <div className="space-y-6">
      <div className="card p-5">
        <div className="mb-3 flex flex-wrap items-end justify-between gap-3">
          <div>
            <h3 className="font-serif text-lg text-indigo-night">Bhinnashtakavarga &amp; Sarvashtakavarga</h3>
            <p className="text-xs text-indigo-ink/55">
              Bindus (benefic points) per house, counted from the Lagna. Each planet&apos;s BAV has 0–8 bindus per sign; SAV totals 337 (average 28 per house).
            </p>
          </div>
          <div className="inline-flex overflow-hidden rounded-lg border border-gold-pale text-xs print:hidden">
            {([["raw", "Bindus"], ["trikona", "Trikona Shodhita"], ["ekadhipatya", "Ekadhipatya Shodhita"]] as [Mode, string][]).map(
              ([m, l]) => (
                <button
                  key={m}
                  onClick={() => setMode(m)}
                  className={`px-3 py-1.5 ${mode === m ? "bg-indigo-night text-white" : "bg-white text-indigo-ink/70 hover:bg-ivory-100"}`}
                >
                  {l}
                </button>
              ),
            )}
          </div>
        </div>
        <div className="overflow-x-auto rounded-lg border border-gold-pale/70">
          <table className="w-full table-fixed border-collapse text-xs">
            <colgroup><col className="w-24" /></colgroup>
            <thead className="bg-ivory-100">
              <tr>
                <th className={`${th} text-left`}>Planet</th>
                {Array.from({ length: 12 }, (_, h) => (
                  <th key={h} className={th}>
                    <div>{h + 1}</div>
                    <div className="font-normal normal-case text-indigo-ink/45">{SIGN_ABBR[houseSign(h)]}</div>
                    <div className="min-h-3 whitespace-normal font-normal normal-case leading-tight text-gold">{(occupants[houseSign(h)] ?? []).join(" ")}</div>
                  </th>
                ))}
                <th className={th}>Total</th>
              </tr>
            </thead>
            <tbody>
              {SEVEN.map((p) => {
                const r = row(p);
                return (
                  <tr key={p} className="border-b border-gold-pale/40">
                    <td className="px-2 py-1.5"><PlanetName p={p} /></td>
                    {r.map((n, h) => (
                      <td key={h} className={`${td} ${bavTone(n, mode)}`}>{n}</td>
                    ))}
                    <td className={`${td} font-semibold text-indigo-night`}>{r.reduce((a, b) => a + b, 0)}</td>
                  </tr>
                );
              })}
              {mode === "raw" && (
                <tr className="border-t-2 border-gold-pale bg-ivory-50">
                  <td className="px-2 py-2 font-semibold text-indigo-night">SAV</td>
                  {av.sav.by_house.map((n, h) => (
                    <td key={h} className={`${td} ${savTone(n)}`}>{n}</td>
                  ))}
                  <td className={`${td} font-bold text-indigo-night`}>{av.sav.total}</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        <p className="mt-2 text-[11px] text-indigo-ink/55">
          {mode === "raw"
            ? "Green: BAV 5+ bindus / SAV 28+ (favourable). Orange: BAV 0–2 / SAV below 25 (weak). Transits through favourable signs give better results."
            : mode === "trikona"
              ? "Trikona Shodhana: the smallest value in each trine (Ari-Leo-Sag, Tau-Vir-Cap, Gem-Lib-Aqu, Can-Sco-Pis) is subtracted from all three."
              : "Ekadhipatya Shodhana: applied after Trikona Shodhana to the pairs of signs owned by one planet, based on which of them are occupied. These values feed the Shodhya Pinda."}
        </p>
      </div>

      <div className="card p-5">
        <h3 className="mb-1 font-serif text-lg text-indigo-night">Shodhya Pinda</h3>
        <p className="mb-3 text-xs text-indigo-ink/55">
          From the Ekadhipatya-reduced BAV: Rasi Pinda (bindus × sign multipliers) + Graha Pinda (bindus in the signs holding planets × planet multipliers). Used in classical longevity and transit timing work.
        </p>
        <div className="overflow-x-auto rounded-lg border border-gold-pale/70">
          <table className="w-full border-collapse text-xs">
            <thead className="bg-ivory-100">
              <tr>
                <th className={`${th} text-left`}>Planet</th>
                <th className={th}>BAV total</th>
                <th className={th}>Bindus where placed</th>
                <th className={th}>Rasi Pinda</th>
                <th className={th}>Graha Pinda</th>
                <th className={th}>Shodhya Pinda</th>
              </tr>
            </thead>
            <tbody>
              {SEVEN.map((p) => {
                const b = av.bav[p];
                return (
                  <tr key={p} className="border-b border-gold-pale/40 last:border-0 even:bg-ivory-50/60">
                    <td className="px-2 py-1.5"><PlanetName p={p} /></td>
                    <td className={td}>{b.total}</td>
                    <td className={td}>{b.bindus_in_own_sign}</td>
                    <td className={td}>{b.rasi_pinda}</td>
                    <td className={td}>{b.graha_pinda}</td>
                    <td className={`${td} font-semibold text-indigo-night`}>{b.shodhya_pinda}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card p-5 print:hidden">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="font-serif text-lg text-indigo-night">Prastara (contributions)</h3>
            <p className="text-xs text-indigo-ink/55">Which of the eight contributors gave a bindu in each house.</p>
          </div>
          <select
            value={prastara}
            onChange={(e) => setPrastara(e.target.value)}
            className="rounded-lg border border-gold-pale bg-white px-2 py-1 text-xs"
          >
            {SEVEN.map((p) => <option key={p} value={p}>{p}&apos;s BAV</option>)}
          </select>
        </div>
        <div className="overflow-x-auto rounded-lg border border-gold-pale/70">
          <table className="w-full table-fixed border-collapse text-xs">
            <colgroup><col className="w-24" /></colgroup>
            <thead className="bg-ivory-100">
              <tr>
                <th className={`${th} text-left`}>From</th>
                {Array.from({ length: 12 }, (_, h) => (
                  <th key={h} className={th}>{h + 1}<div className="font-normal normal-case text-indigo-ink/45">{SIGN_ABBR[houseSign(h)]}</div></th>
                ))}
              </tr>
            </thead>
            <tbody>
              {CONTRIB.map((c) => (
                <tr key={c} className="border-b border-gold-pale/40">
                  <td className="px-2 py-1"><PlanetName p={c} /></td>
                  {Array.from({ length: 12 }, (_, h) => (
                    <td key={h} className={td}>
                      {pr.prastara[c][houseSign(h)] ? <span className="text-gold">●</span> : <span className="text-indigo-ink/15">·</span>}
                    </td>
                  ))}
                </tr>
              ))}
              <tr className="bg-ivory-50">
                <td className="px-2 py-1.5 font-semibold text-indigo-night">Bindus</td>
                {Array.from({ length: 12 }, (_, h) => (
                  <td key={h} className={`${td} font-semibold text-indigo-night`}>{pr.by_sign[houseSign(h)]}</td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div className="flex items-start gap-2 rounded-xl border border-gold-pale/70 bg-ivory-50 p-4 text-[11px] leading-relaxed text-indigo-ink/65">
        <Info size={14} className="mt-0.5 shrink-0 text-gold" />
        <span>
          Computed per BPHS (Ashtakavarga chapters): bindu tables for the seven grahas from the eight contributors (seven grahas and the
          Lagna); Rahu and Ketu are not included, following Parashara. Rasi multipliers 7, 10, 8, 4, 10, 5, 7, 8, 9, 5, 11, 12 (Aries to Pisces);
          planet multipliers Sun 5, Moon 5, Mars 8, Mercury 5, Jupiter 10, Venus 7, Saturn 5.
        </span>
      </div>
    </div>
  );
}
