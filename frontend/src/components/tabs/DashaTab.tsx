"use client";

import { useState } from "react";
import { ChevronRight, Dot } from "lucide-react";
import type { DashaNode, DashaTree, OtherDasha } from "@/lib/types";
import { PLANET_COLOR } from "@/lib/astro";
import { useT, type Translator } from "@/i18n";
import { birthWall, type ZoneMeta } from "@/lib/birthZone";

type Kind = "planet" | "yogini" | "sign";
type SystemId = "vimshottari" | "yogini" | "ashtottari" | "chara" | "kalachakra";
type OtherId = Exclude<SystemId, "vimshottari">;

const SYSTEM_NAME: Record<SystemId, string> = {
  vimshottari: "Vimshottari",
  yogini: "Yogini",
  ashtottari: "Ashtottari",
  chara: "Chara",
  kalachakra: "Kalachakra",
};

function nodeName(T: Translator, kind: Kind, node: DashaNode): string {
  if (kind === "yogini") return `${T.term("yogini", node.lord)} · ${T.term("planet", node.planet ?? "")}`;
  if (kind === "sign") return T.termLabel("sign", node.lord);
  return T.termLabel("planet", node.lord);
}

function shortName(T: Translator, kind: Kind, lord: string): string {
  return T.term(kind === "planet" ? "planet" : kind, lord);
}

function nodeColor(kind: Kind, node: DashaNode): string {
  if (kind === "sign") return "#b8860b";
  return PLANET_COLOR[kind === "yogini" ? node.planet ?? "" : node.lord] ?? "#1e1b4b";
}

function PeriodRow({ node, depth, kind, zone }: { node: DashaNode; depth: number; kind: Kind; zone?: ZoneMeta }) {
  const T = useT();
  const children = node.antardashas ?? node.pratyantardashas ?? [];
  const hasChildren = children.length > 0;
  const [open, setOpen] = useState(node.active && depth < 2);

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
        <span className="inline-block h-2.5 w-2.5 shrink-0 rounded-full" style={{ backgroundColor: nodeColor(kind, node) }} />
        <span className={`font-medium ${node.active ? "text-indigo-night" : "text-indigo-ink/80"}`}>
          {nodeName(T, kind, node)}
        </span>
        {depth === 0 && node.gati && (
          <span className="text-[10px] text-indigo-ink/45">{T.term("kalachakra", node.gati)}</span>
        )}
        {depth === 0 && node.cycle === 2 && (
          <span className="text-[10px] text-indigo-ink/45">{T.t("dashas.cycle2")}</span>
        )}
        {node.active && (
          <span className="chip border-gold/40 bg-gold/15 text-[10px] text-gold">{T.t("overview.activeNow")}</span>
        )}
        <span className="ml-auto whitespace-nowrap text-xs tabular-nums text-indigo-ink/55">
          {T.date(birthWall(node.start, zone), { utc: true })} – {T.date(birthWall(node.end, zone), { utc: true })}
        </span>
      </button>
      {open && children.map((c, i) => <PeriodRow key={c.lord + i} node={c} depth={depth + 1} kind={kind} zone={zone} />)}
    </div>
  );
}

function Running({ path }: { path: string[] }) {
  const T = useT();
  return (
    <div className="ml-auto flex items-center gap-2 text-sm">
      <span className="text-indigo-ink/55">{T.t("overview.runningNow")}</span>
      {path.length ? (
        <span className="rounded-full border border-gold/40 bg-gold/10 px-3 py-1 font-medium text-indigo-night" data-testid="dasha-running">
          {path.join(" › ")}
        </span>
      ) : (
        <span className="text-indigo-ink/50">{T.t("overview.outsideCycle")}</span>
      )}
    </div>
  );
}

function otherNote(T: Translator, d: OtherDasha): string[] {
  const years = (d.balance_years ?? 0).toFixed(2);
  if (d.system === "Yogini") {
    return [T.t("dashas.yoginiNote", {
      yogini: T.term("yogini", d.start_lord),
      planet: T.term("planet", d.mahadashas[0]?.planet ?? ""),
      years,
    })];
  }
  if (d.system === "Ashtottari") {
    const ap = d.applicability;
    return [
      T.t("dashas.ashtottariNote", { lord: T.term("planet", d.start_lord), years }),
      ap?.met
        ? T.t("dashas.ashtottariMet", { house: T.ordinal(ap.rahu_house_from_lagna_lord) })
        : T.t("dashas.ashtottariUnmet"),
    ];
  }
  if (d.system === "Kalachakra") {
    return [T.t("dashas.kalachakraNote", {
      nak: T.term("nakshatra", d.moon_nakshatra ?? ""),
      pada: String(d.moon_pada ?? ""),
      group: T.term("kalachakra", d.group === "apasavya" ? "Apasavya" : "Savya"),
      years: String(d.paramayus ?? ""),
      deha: T.term("sign", d.deha ?? ""),
      jeeva: T.term("sign", d.jeeva ?? ""),
      sign: T.term("sign", d.start_lord),
      bal: years,
    }), T.t("dashas.kalachakraGati")];
  }
  return [T.t("dashas.charaNote", {
    sign: T.term("sign", d.start_lord),
    direction: T.t(d.direction === "backward" ? "dashas.backward" : "dashas.forward"),
  }), T.t("dashas.charaCoLord")];
}

export default function DashaTab({ dasha, dashas, zone }: {
  dasha: DashaTree;
  dashas?: Partial<Record<OtherId, OtherDasha>>;
  /** The chart's zone: every date is shown on the birth place's calendar. */
  zone?: ZoneMeta;
}) {
  const T = useT();
  const [system, setSystem] = useState<SystemId>("vimshottari");
  // Charts saved before Kalachakra existed have no tree for it: offer only what is there.
  const systems: SystemId[] = ["vimshottari", ...(["yogini", "ashtottari", "chara", "kalachakra"] as const).filter((s) => dashas?.[s])];
  const other = system !== "vimshottari" ? dashas?.[system] : undefined;
  const lvl = (x: string) => T.term("dasha_level", x);

  return (
    <div className="space-y-5">
      {systems.length > 1 && (
        <div className="flex flex-wrap items-center gap-2 no-print">
          <span className="text-[11px] uppercase tracking-wide text-indigo-ink/55">{T.t("dashas.system")}</span>
          <div className="inline-flex flex-wrap rounded-lg border border-gold-pale bg-white p-0.5" role="tablist">
            {systems.map((s) => (
              <button
                key={s}
                role="tab"
                aria-selected={system === s}
                data-testid={`dasha-system-${s}`}
                onClick={() => setSystem(s)}
                className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
                  system === s ? "bg-indigo-ink text-ivory-50" : "text-indigo-ink/70"
                }`}
              >
                {T.term("dasha_system", SYSTEM_NAME[s])}
              </button>
            ))}
          </div>
        </div>
      )}

      {other ? (
        <>
          <div className="card p-5">
            <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
              <div>
                <div className="font-serif text-lg text-indigo-night">{T.termLabel("dasha_system", other.system)}</div>
                {otherNote(T, other).map((line, i) => (
                  <div key={i} className="text-xs text-indigo-ink/65">{line}</div>
                ))}
              </div>
              <Running
                path={[other.active.mahadasha, other.active.antardasha]
                  .filter((x): x is string => !!x)
                  .map((x) => shortName(T, other.kind, x))}
              />
            </div>
          </div>
          <div className="card p-3">
            <div className="mb-1 flex items-center justify-between px-2 text-[11px] uppercase tracking-wide text-indigo-ink/50">
              <span>{lvl("Mahadasha")} › {lvl("Antardasha")}</span>
              <span>{T.t("overview.period")}</span>
            </div>
            <div className="max-h-[560px] overflow-y-auto pr-1">
              {other.mahadashas.map((md, i) => (
                <PeriodRow key={other.system + md.lord + i} node={md} depth={0} kind={other.kind} zone={zone} />
              ))}
            </div>
          </div>
        </>
      ) : null}
      {/* Vimshottari always prints, whichever system is on screen. */}
      <div className={other ? "hidden space-y-5 print:block" : "space-y-5"}>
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
              <Running
                path={[dasha.active.mahadasha, dasha.active.antardasha, dasha.active.pratyantardasha]
                  .filter((x): x is string => !!x)
                  .map((x) => T.term("planet", x))}
              />
            </div>
          </div>
          <div className="card p-3">
            <div className="mb-1 flex items-center justify-between px-2 text-[11px] uppercase tracking-wide text-indigo-ink/50">
              <span>{lvl("Mahadasha")} › {lvl("Antardasha")} › {lvl("Pratyantardasha")}</span>
              <span>{T.t("overview.period")}</span>
            </div>
            <div className="max-h-[560px] overflow-y-auto pr-1">
              {dasha.mahadashas.map((md, i) => (
                <PeriodRow key={md.lord + i} node={md} depth={0} kind="planet" zone={zone} />
              ))}
            </div>
          </div>
      </div>
    </div>
  );
}
