"use client";

import type { Kundali } from "@/lib/types";
import { topYogas, runningDasha } from "@/lib/essentials";
import { useT } from "@/i18n";
import { birthWall } from "@/lib/birthZone";

/** Vimshottari nakshatra lords, Ashwini first. */
const NAK_LORDS = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"];

function Fact({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="min-w-0">
      <div className="text-[11px] uppercase tracking-wide text-indigo-ink/55">{label}</div>
      <div className="mt-0.5 text-indigo-night">{children}</div>
    </div>
  );
}

/** The chart's core facts at a glance, above the detailed tabs. */
export default function EssentialsCard({ k }: { k: Kundali }) {
  const T = useT();
  const moon = k.planets.find((p) => p.name === "Moon");
  const run = runningDasha(k.dasha);
  const yogas = topYogas(k.yoga_assessment);

  return (
    <section className="card p-5" data-testid="essentials" aria-labelledby="essentials-title">
      <div className="mb-3 flex flex-wrap items-baseline gap-x-3">
        <h3 id="essentials-title" className="font-serif text-lg text-indigo-night">{T.t("ess.title")}</h3>
        <p className="text-xs text-indigo-ink/55">{T.t("ess.subtitle")}</p>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <Fact label={T.t("ess.lagna")}>
          <div className="font-serif text-lg">{T.termLabel("sign", k.lagna.sign)}</div>
          <div className="text-xs text-indigo-ink/60">
            {k.lagna.dms} · {T.t("ess.lord", { lord: T.term("planet", k.lagna.lord) })}
          </div>
        </Fact>
        {moon && (
          <Fact label={T.t("ess.moon")}>
            <div className="font-serif text-lg">{T.termLabel("sign", moon.sign)}</div>
            <div className="text-xs text-indigo-ink/60">{moon.dms}</div>
          </Fact>
        )}
        {moon && (
          <Fact label={T.t("ess.nakshatra")}>
            <div className="font-serif text-lg">{T.termLabel("nakshatra", moon.nakshatra)}</div>
            <div className="text-xs text-indigo-ink/60">
              {T.t("ess.pada", { pada: moon.pada, lord: T.term("planet", NAK_LORDS[moon.nakshatra_index % 9]) })}
            </div>
          </Fact>
        )}
        <Fact label={T.t("ess.dasha")}>
          {run ? (
            <>
              <div className="font-serif text-lg" data-testid="essentials-dasha">
                {[run.md, run.ad].filter((x): x is string => !!x).map((x) => T.term("planet", x)).join(" › ")}
              </div>
              <div className="text-xs text-indigo-ink/60">
                {run.adEnd
                  ? T.t("ess.adUntil", { date: T.date(birthWall(run.adEnd, k.meta), { utc: true }) })
                  : T.t("ess.until", { date: T.date(birthWall(run.mdEnd, k.meta), { utc: true }) })}
              </div>
            </>
          ) : (
            <div className="text-sm text-indigo-ink/55">{T.t("overview.outsideCycle")}</div>
          )}
        </Fact>
        <Fact label={T.t("ess.yogas")}>
          {yogas.length ? (
            <ul className="space-y-1" data-testid="essentials-yogas">
              {yogas.map((y, i) => (
                <li key={y.name + i} className="text-sm leading-tight">
                  <span className="font-medium">{T.yoga(y.name)}</span>
                  {y.active && (
                    <span className="chip ml-1 border-gold/40 bg-gold/15 text-[10px] text-gold">{T.t("overview.activeNow")}</span>
                  )}
                  <div className="text-[11px] text-indigo-ink/55">
                    {y.planets.map((p) => T.term("planet", p)).join(", ")}
                    {y.band ? ` · ${T.t("ess.score", { band: T.term("band", y.band), score: y.score })}` : ""}
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <div className="text-sm text-indigo-ink/55">{T.t("ess.noYogas")}</div>
          )}
        </Fact>
      </div>
    </section>
  );
}
