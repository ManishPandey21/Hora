import { Sparkles, AlertTriangle } from "lucide-react";
import type { Yoga } from "@/lib/types";
import { PLANET_COLOR } from "@/lib/astro";

function StrengthBar({ value }: { value: number }) {
  const pct = Math.round(Math.max(0, Math.min(1, value)) * 100);
  return (
    <div className="h-1.5 w-full overflow-hidden rounded-full bg-ivory-200">
      <div
        className="h-full rounded-full bg-gradient-to-r from-gold-soft to-gold"
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}

function YogaCard({ y }: { y: Yoga }) {
  const isDosha = y.name.toLowerCase().includes("dosha") || y.name.includes("Kemadruma");
  return (
    <div className="card flex flex-col gap-3 p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2">
          {isDosha ? (
            <AlertTriangle size={16} className="text-saffron" />
          ) : (
            <Sparkles size={16} className="text-gold" />
          )}
          <h4 className="font-serif text-base text-indigo-night">{y.name}</h4>
        </div>
        <div className="flex gap-1">
          {y.planets.map((p) => (
            <span
              key={p}
              className="inline-flex h-6 items-center rounded-full px-2 text-[10px] font-semibold text-white"
              style={{ backgroundColor: PLANET_COLOR[p] ?? "#1e1b4b" }}
            >
              {p}
            </span>
          ))}
        </div>
      </div>
      <p className="text-sm leading-relaxed text-indigo-ink/80">{y.basis}</p>
      <div className="mt-auto">
        <div className="mb-1 flex justify-between text-[10px] uppercase tracking-wide text-indigo-ink/50">
          <span>Indicative strength</span>
          <span>{Math.round(y.strength * 100)}%</span>
        </div>
        <StrengthBar value={y.strength} />
      </div>
    </div>
  );
}

export default function YogasTab({ yogas }: { yogas: Yoga[] }) {
  const present = yogas.filter((y) => y.present);
  const absent = yogas.filter((y) => !y.present);

  return (
    <div className="space-y-6">
      {present.length > 0 ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {present.map((y, i) => (
            <YogaCard key={y.name + i} y={y} />
          ))}
        </div>
      ) : (
        <div className="card p-6 text-sm text-indigo-ink/70">
          No major classical yogas were programmatically detected in this chart from the
          current rule set. Subtle combinations may still be read manually.
        </div>
      )}

      {absent.length > 0 && (
        <div className="card p-5">
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-indigo-ink/55">
            Checked and not present
          </h4>
          <ul className="space-y-1 text-sm text-indigo-ink/70">
            {absent.map((y, i) => (
              <li key={y.name + i}>
                <span className="font-medium text-indigo-night">{y.name}:</span> {y.basis}
              </li>
            ))}
          </ul>
        </div>
      )}

      <p className="text-xs text-indigo-ink/45">
        Yogas are detected from the computed placements, dignities and house lordships per
        Brihat Parashara Hora Shastra. Strength values are indicative heuristics, not a formal
        Shadbala, and classical cancellations (e.g. Neecha Bhanga, Kemadruma breaks) may modify
        the final result.
      </p>
    </div>
  );
}
