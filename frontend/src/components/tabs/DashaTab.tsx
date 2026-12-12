"use client";

import { useState } from "react";
import { ChevronRight, Dot } from "lucide-react";
import type { DashaNode, DashaTree } from "@/lib/types";
import { PLANET_COLOR } from "@/lib/astro";
import { useT } from "@/i18n";

function PeriodRow({
  node,
  depth,
}: {
  node: DashaNode;
  depth: number;
}) {
  const T = useT();
  const children = node.antardashas ?? node.pratyantardashas ?? [];
  const hasChildren = children.length > 0;
  const [open, setOpen] = useState(node.active && depth < 2);
  const color = PLANET_COLOR[node.lord] ?? "#1e1b4b";

  return (
    <div>
      <button
        onClick={() => hasChildren && setOpen((o) => !o)}
        className={`flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-sm transition ${
          node.active ? "bg-gold/10" : "hover:bg-ivory-100"
        }`}
        style={{ paddingLeft: depth * 18 + 8 }}
      >
        {hasChildren ? (
          <ChevronRight
            size={14}
            className={`shrink-0 text-indigo-ink/50 transition-transform ${open ? "rotate-90" : ""}`}
          />
        ) : (
          <Dot size={14} className="shrink-0 text-indigo-ink/30" />
        )}
        <span
          className="inline-block h-2.5 w-2.5 shrink-0 rounded-full"
          style={{ backgroundColor: color }}
        />
        <span className={`font-medium ${node.active ? "text-indigo-night" : "text-indigo-ink/80"}`}>
          {T.termLabel("planet", node.lord)}
        </span>
        {node.active && (
          <span className="chip border-gold/40 bg-gold/15 text-[10px] text-gold">{T.t("overview.activeNow")}</span>
        )}
        <span className="ml-auto whitespace-nowrap text-xs tabular-nums text-indigo-ink/55">
          {T.date(node.start)} – {T.date(node.end)}
        </span>
      </button>
      {open &&
        children.map((c, i) => <PeriodRow key={c.lord + i} node={c} depth={depth + 1} />)}
    </div>
  );
}

export default function DashaTab({ dasha }: { dasha: DashaTree }) {
  const T = useT();
  const { active } = dasha;
  return (
    <div className="space-y-5">
      <div className="card p-5">
        <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
          <div>
            <div className="text-[11px] uppercase tracking-wide text-indigo-ink/55">
              {T.t("overview.vimshottariMoonIn", { nakshatra: T.term("nakshatra", dasha.moon_nakshatra) })}
            </div>
            <div className="font-serif text-lg text-indigo-night">
              {T.t("overview.startingDasha", {
                lord: T.term("planet", dasha.start_lord),
                years: dasha.balance_years.toFixed(2),
              })}
            </div>
          </div>
          <div className="ml-auto flex items-center gap-2 text-sm">
            <span className="text-indigo-ink/55">{T.t("overview.runningNow")}</span>
            {active.mahadasha ? (
              <span className="rounded-full border border-gold/40 bg-gold/10 px-3 py-1 font-medium text-indigo-night">
                {T.term("planet", active.mahadasha)}
                {active.antardasha ? ` › ${T.term("planet", active.antardasha)}` : ""}
                {active.pratyantardasha ? ` › ${T.term("planet", active.pratyantardasha)}` : ""}
              </span>
            ) : (
              <span className="text-indigo-ink/50">{T.t("overview.outsideCycle")}</span>
            )}
          </div>
        </div>
      </div>

      <div className="card p-3">
        <div className="mb-1 flex items-center justify-between px-2 text-[11px] uppercase tracking-wide text-indigo-ink/50">
          <span>{T.term("dasha_level", "Mahadasha")} › {T.term("dasha_level", "Antardasha")} › {T.term("dasha_level", "Pratyantardasha")}</span>
          <span>{T.t("overview.period")}</span>
        </div>
        <div className="max-h-[560px] overflow-y-auto pr-1">
          {dasha.mahadashas.map((md, i) => (
            <PeriodRow key={md.lord + i} node={md} depth={0} />
          ))}
        </div>
      </div>
    </div>
  );
}
