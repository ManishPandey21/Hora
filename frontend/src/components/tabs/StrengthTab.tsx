import { Info } from "lucide-react";
import type { Kundali } from "@/lib/types";
import { PLANET_COLOR } from "@/lib/astro";

const SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"];
const ORD = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th", "10th", "11th", "12th"];
const f2 = (n: number) => n.toFixed(2);

/** % of required Shadbala, drawn against a 100% reference mark (max scale 200%). */
function PctBar({ pct }: { pct: number }) {
  const w = Math.max(0, Math.min(pct, 200)) / 2;
  const ok = pct >= 100;
  return (
    <div className="flex items-center gap-2">
      <div className="relative h-2 w-24 overflow-hidden rounded-full bg-ivory-200">
        <div className={`h-full ${ok ? "bg-emerald-500" : "bg-saffron"}`} style={{ width: `${w}%` }} />
        <div className="absolute inset-y-0 left-1/2 w-px bg-indigo-night/40" title="100% of required" />
      </div>
      <span className={`w-14 text-right font-semibold ${ok ? "text-emerald-700" : "text-saffron"}`}>
        {pct.toFixed(1)}%
      </span>
    </div>
  );
}

function PlanetName({ p }: { p: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 font-medium text-indigo-night">
      <span className="h-2 w-2 rounded-full" style={{ backgroundColor: PLANET_COLOR[p] ?? "#1e1b4b" }} />
      {p}
    </span>
  );
}

const th = "border-b border-gold-pale/70 px-2.5 py-2 text-left text-[10px] font-semibold uppercase tracking-wide text-indigo-ink/55";
const td = "px-2.5 py-1.5 text-indigo-ink/80 tabular-nums";

export default function StrengthTab({ k }: { k: Kundali }) {
  const sb = k.shadbala;
  const bb = k.bhava_bala;
  if (!sb || !bb) {
    return <div className="card p-6 text-sm text-indigo-ink/60">Strength data is not available for this chart.</div>;
  }
  const ctx = sb.context;

  return (
    <div className="space-y-6">
      {/* Shadbala summary */}
      <div className="card p-5">
        <h3 className="mb-1 font-serif text-lg text-indigo-night">Shadbala (Six-fold Planetary Strength)</h3>
        <p className="mb-3 text-xs text-indigo-ink/55">
          60 virupas = 1 rupa. % Strength compares the total with the BPHS minimum for each planet; at or above 100% the planet is strong enough to deliver its results.
        </p>
        <div className="overflow-x-auto rounded-lg border border-gold-pale/70">
          <table className="w-full border-collapse text-xs">
            <thead className="bg-ivory-100">
              <tr>
                <th className={th}>Planet</th>
                <th className={`${th} text-right`}>Shadbala</th>
                <th className={`${th} text-right`}>In rupas</th>
                <th className={`${th} text-right`}>Required</th>
                <th className={th}>% Strength</th>
                <th className={`${th} text-right`}>Ishta Phala</th>
                <th className={`${th} text-right`}>Kashta Phala</th>
                <th className={`${th} text-right`}>Rank</th>
              </tr>
            </thead>
            <tbody>
              {SEVEN.map((p) => {
                const v = sb.planets[p];
                return (
                  <tr key={p} className="border-b border-gold-pale/40 last:border-0 even:bg-ivory-50/60">
                    <td className={td}><PlanetName p={p} /></td>
                    <td className={`${td} text-right`}>{f2(v.total_virupas)}</td>
                    <td className={`${td} text-right font-semibold text-indigo-night`}>{f2(v.rupas)}</td>
                    <td className={`${td} text-right`}>{f2(v.required_rupas)}</td>
                    <td className={td}><PctBar pct={v.strength_pct} /></td>
                    <td className={`${td} text-right text-emerald-700`}>{f2(v.ishta_phala)}</td>
                    <td className={`${td} text-right text-saffron`}>{f2(v.kashta_phala)}</td>
                    <td className={`${td} text-right`}>{v.rank}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Components */}
      <div className="card p-5">
        <h3 className="mb-3 font-serif text-lg text-indigo-night">Shadbala Components (virupas)</h3>
        <div className="overflow-x-auto rounded-lg border border-gold-pale/70">
          <table className="w-full border-collapse text-xs">
            <thead className="bg-ivory-100">
              <tr>
                {["Planet", "Sthana", "Dig", "Kala", "Chesta", "Naisargika", "Drik", "Total"].map((h, i) => (
                  <th key={h} className={`${th} ${i ? "text-right" : ""}`}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {SEVEN.map((p) => {
                const v = sb.planets[p];
                return (
                  <tr key={p} className="border-b border-gold-pale/40 last:border-0 even:bg-ivory-50/60">
                    <td className={td}><PlanetName p={p} /></td>
                    {[v.sthana, v.dig, v.kala, v.chesta, v.naisargika, v.drik].map((x, i) => (
                      <td key={i} className={`${td} text-right ${x < 0 ? "text-saffron" : ""}`}>{f2(x)}</td>
                    ))}
                    <td className={`${td} text-right font-semibold text-indigo-night`}>{f2(v.total_virupas)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="mt-3 text-[11px] leading-relaxed text-indigo-ink/55">
          Birth by {ctx.birth_by_day ? "day" : "night"} · Vara lord {ctx.vara_lord} · Hora lord {ctx.hora_lord} ·
          Tribhaga lord {ctx.tribhaga_lord} · Abda lord {ctx.abda_lord} · Masa lord {ctx.masa_lord} ·
          Natural benefics: {ctx.natural_benefics.join(", ")}
          {ctx.planetary_wars.length > 0 &&
            ` · Planetary war: ${ctx.planetary_wars.map((w) => `${w.planets.join("–")} (won by ${w.winner})`).join("; ")}`}
        </p>
      </div>

      {/* Bhava Bala */}
      <div className="card p-5">
        <h3 className="mb-1 font-serif text-lg text-indigo-night">Bhava Bala (House Strength)</h3>
        <p className="mb-3 text-xs text-indigo-ink/55">
          Bhava Bala = Lord&apos;s Shadbala + Bhava Dig Bala + Bhava Drishti (Drig) Bala, measured at the {bb.bhava_madhya_method} bhava madhya.
        </p>
        <div className="overflow-x-auto rounded-lg border border-gold-pale/70">
          <table className="w-full border-collapse text-xs">
            <thead className="bg-ivory-100">
              <tr>
                <th className={th}>House</th>
                <th className={`${th} text-right`}>Bhava Bala</th>
                <th className={`${th} text-right`}>In rupas</th>
                <th className={`${th} text-right`}>Lord&apos;s bala</th>
                <th className={`${th} text-right`}>Dig Bala</th>
                <th className={`${th} text-right`}>Drig Bala</th>
                <th className={`${th} text-right`}>Rank</th>
              </tr>
            </thead>
            <tbody>
              {bb.houses.map((r) => (
                <tr key={r.house} className="border-b border-gold-pale/40 last:border-0 even:bg-ivory-50/60">
                  <td className={td}>
                    <span className="font-medium text-indigo-night">{ORD[r.house - 1]}</span>
                    <span className="ml-1.5 text-indigo-ink/50">{r.madhya_sign} · lord {r.lord}</span>
                  </td>
                  <td className={`${td} text-right`}>{f2(r.total_virupas)}</td>
                  <td className={`${td} text-right font-semibold text-indigo-night`}>{f2(r.rupas)}</td>
                  <td className={`${td} text-right`}>{f2(r.lord_bala)}</td>
                  <td className={`${td} text-right`}>{f2(r.dig_bala)}</td>
                  <td className={`${td} text-right ${r.drishti_bala < 0 ? "text-saffron" : ""}`}>{f2(r.drishti_bala)}</td>
                  <td className={`${td} text-right`}>{r.rank}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="flex items-start gap-2 rounded-xl border border-gold-pale/70 bg-ivory-50 p-4 text-[11px] leading-relaxed text-indigo-ink/65">
        <Info size={14} className="mt-0.5 shrink-0 text-gold" />
        <span>
          Computed per BPHS (ch. 27–28) as worked out in B.V. Raman&apos;s <em>Graha and Bhava Balas</em>: Hindu sunrise,
          Sripati bhavas, Saptavargaja over D1/D2/D3/D7/D9/D12/D30, Chesta by Chesta-kendra (Sun = Ayana, Moon = Paksha).
          Ishta Phala = √(Uchcha × Chesta); Kashta Phala = √((60−Uchcha)(60−Chesta)). Small differences from other
          software arise from such conventions.
        </span>
      </div>
    </div>
  );
}
