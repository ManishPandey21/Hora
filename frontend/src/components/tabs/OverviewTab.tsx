"use client";

import type { Kundali } from "@/lib/types";
import KundaliChart from "@/components/charts/KundaliChart";
import PlanetTable from "@/components/PlanetTable";
import { d1Model, vargaModel } from "@/lib/chart";
import { useT } from "@/i18n";

export default function OverviewTab({
  k,
  style,
}: {
  k: Kundali;
  style: "north" | "south";
}) {
  const T = useT();
  const d1 = d1Model(k, T);
  const d9 = k.vargas?.D9 ? vargaModel(k.vargas.D9, T) : null;
  const extraVargas = (["D2", "D4", "D7", "D10", "D24"] as const)
    .filter((v) => k.vargas?.[v])
    .map((v) => ({ v, chart: k.vargas[v], model: vargaModel(k.vargas[v], T) }));

  return (
    <div className="space-y-6">
      <div className="grid gap-6 md:grid-cols-2 print-grid">
        <div className="card p-5">
          <KundaliChart
            style={style}
            lagnaSign={d1.lagnaSign}
            placements={d1.placements}
            details={d1.details}
            title={T.t("overview.d1Title")}
          />
        </div>
        {d9 && (
          <div className="card p-5">
            <KundaliChart
              style={style}
              lagnaSign={d9.lagnaSign}
              placements={d9.placements}
              details={d9.details}
              title={T.t("overview.d9Title")}
            />
          </div>
        )}
      </div>

      <div className="card p-5 print-break">
        <h3 className="mb-3 font-serif text-lg text-indigo-night">{T.t("overview.planetaryPositions")}</h3>
        <PlanetTable k={k} />
        <p className="mt-3 text-xs text-indigo-ink/50">
          {T.t("overview.calcMeta", {
            ayanamsa: k.meta.ayanamsa,
            value: k.meta.ayanamsa_value,
            nodes: k.meta.node_type === "true" ? T.t("overview.nodesTrue") : T.t("overview.nodesMean"),
            engine: k.meta.engine,
          })}
        </p>
      </div>

      {extraVargas.length > 0 && (
        <div className="card p-5">
          <h3 className="mb-4 font-serif text-lg text-indigo-night">{T.t("overview.divisionalCharts")}</h3>
          <div className="grid gap-6 sm:grid-cols-2">
            {extraVargas.map(({ v, chart, model }) => (
              <div key={v} className="flex flex-col items-center">
                <KundaliChart
                  style={style}
                  lagnaSign={model.lagnaSign}
                  placements={model.placements}
                  details={model.details}
                  title={`${v} · ${T.term("varga", chart.name)}`}
                  size={280}
                />
              </div>
            ))}
          </div>
          <p className="mt-3 text-xs text-indigo-ink/50">
            {T.t("overview.vargaNote")}
          </p>
        </div>
      )}
    </div>
  );
}
