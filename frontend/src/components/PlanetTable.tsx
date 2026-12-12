"use client";

import type { Kundali } from "@/lib/types";
import { PLANET_GLYPH, dignityBadge } from "@/lib/astro";
import { useT } from "@/i18n";

export default function PlanetTable({ k }: { k: Kundali }) {
  const T = useT();
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-sm">
        <thead>
          <tr className="border-b border-gold-pale text-left text-[11px] uppercase tracking-wide text-indigo-ink/60">
            <th className="py-2 pr-3 font-medium">{T.t("overview.colPlanet")}</th>
            <th className="py-2 pr-3 font-medium">{T.t("overview.colSign")}</th>
            <th className="py-2 pr-3 font-medium">{T.t("overview.colDegree")}</th>
            <th className="py-2 pr-3 font-medium">{T.t("overview.colHouse")}</th>
            <th className="py-2 pr-3 font-medium">{T.t("overview.colNakshatra")}</th>
            <th className="py-2 pr-3 font-medium">{T.t("overview.colPada")}</th>
            <th className="py-2 pr-3 font-medium">{T.t("overview.colDignity")}</th>
            <th className="py-2 pr-3 font-medium">{T.t("overview.colState")}</th>
          </tr>
        </thead>
        <tbody>
          {k.planets.map((p) => {
            const badge = p.dignity ? dignityBadge(p.dignity.status) : null;
            return (
              <tr key={p.name} className="border-b border-gold-pale/40 last:border-0">
                <td className="py-2 pr-3 font-medium text-indigo-night">
                  <span className="mr-1 text-gold">{PLANET_GLYPH[p.name] ?? ""}</span>
                  {T.termLabel("planet", p.name)}
                </td>
                <td className="py-2 pr-3">{T.termLabel("sign", p.sign)}</td>
                <td className="py-2 pr-3 tabular-nums">{p.dms}</td>
                <td className="py-2 pr-3 tabular-nums">{p.name === "Ascendant" ? "1" : p.house}</td>
                <td className="py-2 pr-3">{T.termLabel("nakshatra", p.nakshatra)}</td>
                <td className="py-2 pr-3 tabular-nums">{p.pada}</td>
                <td className="py-2 pr-3">
                  {badge ? (
                    <span className={`chip ${badge.cls}`}>{T.termLabel("dignity", badge.label)}</span>
                  ) : (
                    <span className="text-indigo-ink/40">—</span>
                  )}
                </td>
                <td className="py-2 pr-3 text-xs">
                  <span className="flex gap-1">
                    {p.retrograde && p.name !== "Ascendant" && (
                      <span className="chip border-amber-200 bg-amber-50 text-amber-700">{T.t("overview.retro")}</span>
                    )}
                    {p.combust && (
                      <span className="chip border-saffron/30 bg-saffron/10 text-saffron">{T.t("overview.combust")}</span>
                    )}
                    {!p.retrograde && !p.combust && <span className="text-indigo-ink/30">—</span>}
                  </span>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
