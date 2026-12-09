import type { Kundali } from "@/lib/types";
import KundaliChart from "@/components/charts/KundaliChart";
import PlanetTable from "@/components/PlanetTable";
import { d1Model, vargaModel } from "@/lib/chart";

export default function OverviewTab({
  k,
  style,
}: {
  k: Kundali;
  style: "north" | "south";
}) {
  const d1 = d1Model(k);
  const d9 = k.vargas?.D9 ? vargaModel(k.vargas.D9) : null;
  const extraVargas = (["D2", "D4", "D7", "D10", "D24"] as const)
    .filter((v) => k.vargas?.[v])
    .map((v) => ({ v, chart: k.vargas[v], model: vargaModel(k.vargas[v]) }));

  return (
    <div className="space-y-6">
      <div className="grid gap-6 md:grid-cols-2 print-grid">
        <div className="card p-5">
          <KundaliChart
            style={style}
            lagnaSign={d1.lagnaSign}
            placements={d1.placements}
            details={d1.details}
            title="D1 · Rashi (Birth Chart)"
          />
        </div>
        {d9 && (
          <div className="card p-5">
            <KundaliChart
              style={style}
              lagnaSign={d9.lagnaSign}
              placements={d9.placements}
              details={d9.details}
              title="D9 · Navamsha"
            />
          </div>
        )}
      </div>

      <div className="card p-5 print-break">
        <h3 className="mb-3 font-serif text-lg text-indigo-night">Planetary Positions</h3>
        <PlanetTable k={k} />
        <p className="mt-3 text-xs text-indigo-ink/50">
          Ayanamsa: {k.meta.ayanamsa} ({k.meta.ayanamsa_value}°) · Nodes:{" "}
          {k.meta.node_type === "true" ? "True" : "Mean"} · Houses: whole-sign ·{" "}
          {k.meta.engine}
        </p>
      </div>

      {extraVargas.length > 0 && (
        <div className="card p-5">
          <h3 className="mb-4 font-serif text-lg text-indigo-night">Divisional Charts (Vargas)</h3>
          <div className="grid gap-6 sm:grid-cols-2">
            {extraVargas.map(({ v, chart, model }) => (
              <div key={v} className="flex flex-col items-center">
                <KundaliChart
                  style={style}
                  lagnaSign={model.lagnaSign}
                  placements={model.placements}
                  details={model.details}
                  title={`${v} · ${chart.name}`}
                  size={280}
                />
              </div>
            ))}
          </div>
          <p className="mt-3 text-xs text-indigo-ink/50">
            D2 (Hora) refines wealth; D4 (Chaturthamsha) property &amp; fixed assets; D7
            (Saptamsha) progeny; D9 (Navamsha) marriage &amp; dharma/inner strength; D10
            (Dashamsha) career &amp; profession; D24 (Chaturvimshamsha) education &amp; learning.
          </p>
        </div>
      )}
    </div>
  );
}
