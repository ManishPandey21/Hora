import { Info } from "lucide-react";
import type { Kundali } from "@/lib/types";
import { PLANET_COLOR } from "@/lib/astro";
import { useT } from "@/i18n";
import type { UiKey } from "@/i18n/ui/en";

const SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"];
const f2 = (n: number) => n.toFixed(2);

/** % of required Shadbala, drawn against a 100% reference mark (max scale 200%). */
function PctBar({ pct }: { pct: number }) {
  const T = useT();
  const w = Math.max(0, Math.min(pct, 200)) / 2;
  const ok = pct >= 100;
  return (
    <div className="flex items-center gap-2">
      <div className="relative h-2 w-24 overflow-hidden rounded-full bg-ivory-200">
        <div className={`h-full ${ok ? "bg-emerald-500" : "bg-saffron"}`} style={{ width: `${w}%` }} />
        <div className="absolute inset-y-0 left-1/2 w-px bg-indigo-night/40" title={T.t("yogas.pctRefTitle")} />
      </div>
      <span className={`w-14 text-right font-semibold ${ok ? "text-emerald-700" : "text-saffron"}`}>
        {pct.toFixed(1)}%
      </span>
    </div>
  );
}

function PlanetName({ p }: { p: string }) {
  const T = useT();
  return (
    <span className="inline-flex items-center gap-1.5 font-medium text-indigo-night">
      <span className="h-2 w-2 rounded-full" style={{ backgroundColor: PLANET_COLOR[p] ?? "#1e1b4b" }} />
      {T.termLabel("planet", p)}
    </span>
  );
}

const th = "border-b border-gold-pale/70 px-2.5 py-2 text-left text-[10px] font-semibold uppercase tracking-wide text-indigo-ink/55";
const td = "px-2.5 py-1.5 text-indigo-ink/80 tabular-nums";
const COMPONENT_COLS: UiKey[] = [
  "yogas.colPlanet", "yogas.colSthana", "yogas.colDig", "yogas.colKala",
  "yogas.colChesta", "yogas.colNaisargika", "yogas.colDrik", "yogas.colTotal",
];

export default function StrengthTab({ k }: { k: Kundali }) {
  const T = useT();
  const sb = k.shadbala;
  const bb = k.bhava_bala;
  if (!sb || !bb) {
    return <div className="card p-6 text-sm text-indigo-ink/60">{T.t("yogas.strengthNotAvailable")}</div>;
  }
  const ctx = sb.context;

  return (
    <div className="space-y-6">
      {/* Shadbala summary */}
      <div className="card p-5">
        <h3 className="mb-1 font-serif text-lg text-indigo-night">{T.t("yogas.shadbalaTitle")}</h3>
        <p className="mb-3 text-xs text-indigo-ink/55">
          {T.t("yogas.shadbalaIntro")}
        </p>
        <div className="overflow-x-auto rounded-lg border border-gold-pale/70">
          <table className="w-full border-collapse text-xs">
            <thead className="bg-ivory-100">
              <tr>
                <th className={th}>{T.t("yogas.colPlanet")}</th>
                <th className={`${th} text-right`}>{T.t("yogas.colShadbala")}</th>
                <th className={`${th} text-right`}>{T.t("yogas.colInRupas")}</th>
                <th className={`${th} text-right`}>{T.t("yogas.colRequired")}</th>
                <th className={th}>{T.t("yogas.colPctStrength")}</th>
                <th className={`${th} text-right`}>{T.t("yogas.colIshtaPhala")}</th>
                <th className={`${th} text-right`}>{T.t("yogas.colKashtaPhala")}</th>
                <th className={`${th} text-right`}>{T.t("yogas.colRank")}</th>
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
        <h3 className="mb-3 font-serif text-lg text-indigo-night">{T.t("yogas.componentsTitle")}</h3>
        <div className="overflow-x-auto rounded-lg border border-gold-pale/70">
          <table className="w-full border-collapse text-xs">
            <thead className="bg-ivory-100">
              <tr>
                {COMPONENT_COLS.map((h, i) => (
                  <th key={h} className={`${th} ${i ? "text-right" : ""}`}>{T.t(h)}</th>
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
          {T.t("yogas.strengthContext", {
            birth: T.t(ctx.birth_by_day ? "yogas.day" : "yogas.night"),
            vara: T.term("planet", ctx.vara_lord),
            hora: T.term("planet", ctx.hora_lord),
            tribhaga: T.term("planet", ctx.tribhaga_lord),
            abda: T.term("planet", ctx.abda_lord),
            masa: T.term("planet", ctx.masa_lord),
            benefics: ctx.natural_benefics.map((p) => T.term("planet", p)).join(", "),
          })}
          {ctx.planetary_wars.length > 0 &&
            T.t("yogas.planetaryWar", {
              wars: ctx.planetary_wars
                .map((w) => T.t("yogas.warWonBy", {
                  planets: w.planets.map((p) => T.term("planet", p)).join("–"),
                  winner: T.term("planet", w.winner),
                }))
                .join("; "),
            })}
        </p>
      </div>

      {/* Bhava Bala */}
      <div className="card p-5">
        <h3 className="mb-1 font-serif text-lg text-indigo-night">{T.t("yogas.bhavaBalaTitle")}</h3>
        <p className="mb-3 text-xs text-indigo-ink/55">
          {T.t("yogas.bhavaBalaIntro", { method: bb.bhava_madhya_method })}
        </p>
        <div className="overflow-x-auto rounded-lg border border-gold-pale/70">
          <table className="w-full border-collapse text-xs">
            <thead className="bg-ivory-100">
              <tr>
                <th className={th}>{T.t("yogas.colHouse")}</th>
                <th className={`${th} text-right`}>{T.t("yogas.colBhavaBala")}</th>
                <th className={`${th} text-right`}>{T.t("yogas.colInRupas")}</th>
                <th className={`${th} text-right`}>{T.t("yogas.colLordsBala")}</th>
                <th className={`${th} text-right`}>{T.t("yogas.colDigBala")}</th>
                <th className={`${th} text-right`}>{T.t("yogas.colDrigBala")}</th>
                <th className={`${th} text-right`}>{T.t("yogas.colRank")}</th>
              </tr>
            </thead>
            <tbody>
              {bb.houses.map((r) => (
                <tr key={r.house} className="border-b border-gold-pale/40 last:border-0 even:bg-ivory-50/60">
                  <td className={td}>
                    <span className="font-medium text-indigo-night">{T.ordinal(r.house)}</span>
                    <span className="ml-1.5 text-indigo-ink/50">{T.t("yogas.signLord", { sign: T.term("sign", r.madhya_sign), lord: T.term("planet", r.lord) })}</span>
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
          {T.t("yogas.methodNoteBefore")}<em>{T.t("yogas.methodNoteBook")}</em>{T.t("yogas.methodNoteAfter")}
        </span>
      </div>
    </div>
  );
}
