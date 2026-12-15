"use client";

import { useState } from "react";
import { Sparkles, AlertTriangle, ShieldCheck, CalendarClock, ChevronDown, Zap } from "lucide-react";
import type { AssessedYoga, Band, Kundali } from "@/lib/types";
import { PLANET_COLOR } from "@/lib/astro";
import { useT } from "@/i18n";
import { localWall } from "@/lib/birthZone";
import type { UiKey } from "@/i18n/ui/en";

const BAND_PILL: Record<Band, string> = {
  Full: "bg-emerald-100 text-emerald-800",
  Half: "bg-amber-100 text-amber-800",
  Quarter: "bg-orange-100 text-saffron",
};

function badgeCls(b: string) {
  if (b === "Yogakaraka") return "bg-gold/20 text-indigo-night";
  if (b.includes("Benefic")) return "bg-emerald-50 text-emerald-800";
  if (b.includes("Malefic") || b === "Maraka" || b === "Baadhaka") return "bg-orange-50 text-saffron";
  return "bg-ivory-100 text-indigo-ink/70";
}

function Meter({ y, intensity }: { y: AssessedYoga; intensity?: boolean }) {
  const T = useT();
  if (!y.band) return null;
  return (
    <div>
      <div className="mb-1 flex justify-between text-[10px] uppercase tracking-wide text-indigo-ink/50">
        <span>{T.t(intensity ? "yogas.meterIntensity" : "yogas.meterStrength", { band: T.term("band", y.band) })}</span>
        <span>{y.score}%</span>
      </div>
      <div className="relative h-1.5 w-full overflow-hidden rounded-full bg-ivory-200">
        <div className="h-full rounded-full bg-gradient-to-r from-gold-soft to-gold" style={{ width: `${y.score}%` }} />
        {[34, 67].map((t) => (
          <span key={t} className="absolute top-0 h-full w-px bg-white/80" style={{ left: `${t}%` }} />
        ))}
      </div>
    </div>
  );
}

function Planets({ y }: { y: AssessedYoga }) {
  const T = useT();
  return (
    <div className="flex flex-wrap gap-2">
      {y.planets.map((p) => (
        <div key={p} className="flex flex-wrap items-center gap-1">
          <span
            className="inline-flex h-5 items-center rounded-full px-2 text-[10px] font-semibold text-white"
            style={{ backgroundColor: PLANET_COLOR[p] ?? "#1e1b4b" }}
          >
            {T.termLabel("planet", p)}
          </span>
          {(y.badges[p] ?? []).map((b) => (
            <span key={b} className={`rounded px-1.5 py-0.5 text-[9px] font-semibold ${badgeCls(b)}`}>{T.term("badge", b)}</span>
          ))}
        </div>
      ))}
    </div>
  );
}

function Season({ y, verb }: { y: AssessedYoga; verb: UiKey }) {
  const T = useT();
  const [open, setOpen] = useState(false);
  const s = y.season;
  if (!s) return null;
  return (
    <div className="text-[11px]">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="inline-flex items-center gap-1 rounded-full border border-gold-pale bg-ivory-50 px-2 py-0.5 font-semibold text-indigo-night hover:bg-ivory-100"
      >
        <CalendarClock size={11} className="text-gold" />
        {T.t(verb, { label: s.label })}
        <ChevronDown size={11} className={open ? "rotate-180" : ""} />
      </button>
      {open && (
        <div className="mt-1 rounded-md bg-ivory-50 px-2 py-1 text-indigo-ink/70">
          {T.t("yogas.seasonPeriod", { md: T.term("planet", s.md), ad: T.term("planet", s.ad), from: T.date(localWall(s.from), { utc: true }), to: T.date(localWall(s.to), { utc: true }) })}{" "}
          {T.t(s.pair ? "yogas.seasonPair" : "yogas.seasonSingle")}
        </div>
      )}
    </div>
  );
}

function YogaCard({ y }: { y: AssessedYoga }) {
  const T = useT();
  const reasons = y.reasons ?? [];
  return (
    <div className="card flex flex-col gap-3 p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2">
          <Sparkles size={16} className="text-gold" />
          <h4 className="font-serif text-base text-indigo-night">{T.yogaLabel(y.name)}</h4>
        </div>
        {y.active && (
          <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-semibold text-emerald-800">
            <Zap size={10} /> {T.t("yogas.active")}
          </span>
        )}
      </div>
      <Planets y={y} />
      {y.active && (
        <div className="text-[11px] text-indigo-ink/65">{T.t("yogas.running", { levels: y.active_levels.join(" · ") })}</div>
      )}
      {y.band && y.band !== "Full" && reasons.length > 0 ? (
        <div className="flex flex-wrap gap-1">
          {reasons.map((r, i) => (
            <span key={r} className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${BAND_PILL[y.band!]}`}>
              {i === 0 ? T.t("yogas.bandStrength", { band: T.term("band", y.band!), reason: r }) : r}
            </span>
          ))}
        </div>
      ) : reasons.length > 0 ? (
        <div className="text-[10px] text-indigo-ink/50">{T.t("yogas.caveats", { reasons: reasons.join(" · ") })}</div>
      ) : null}
      <p className="text-sm leading-relaxed text-indigo-ink/80">{y.basis}</p>
      {!y.active && <Season y={y} verb="yogas.activatesIn" />}
      <div className="mt-auto"><Meter y={y} /></div>
    </div>
  );
}

function DoshaCard({ y }: { y: AssessedYoga }) {
  const T = useT();
  return (
    <div className="card flex flex-col gap-3 p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2">
          <AlertTriangle size={16} className="text-saffron" />
          <h4 className="font-serif text-base text-indigo-night">{T.yogaLabel(y.name)}</h4>
        </div>
        {y.active && (
          <span className="shrink-0 rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
            {T.t("yogas.activeNowIntensity", { band: y.band ? T.term("band", y.band) : "" })}
          </span>
        )}
      </div>
      <Planets y={y} />
      {y.active && <div className="text-[11px] text-indigo-ink/65">{T.t("yogas.running", { levels: y.active_levels.join(" · ") })}</div>}
      <p className="text-sm leading-relaxed text-indigo-ink/80">{y.basis}</p>
      {!y.active && <Season y={y} verb="yogas.peaksIn" />}
      <p className="text-[11px] text-indigo-ink/55">{T.t("yogas.remediesNote")}</p>
      <div className="mt-auto"><Meter y={y} intensity /></div>
    </div>
  );
}

function Group({ title, hint, items, empty }: { title: string; hint: string; items: AssessedYoga[]; empty: string }) {
  return (
    <div>
      <div className="mb-3 flex items-baseline gap-2">
        <h3 className="font-serif text-lg text-indigo-night">{title}</h3>
        <span className="rounded-full bg-ivory-100 px-2 text-[11px] font-semibold text-indigo-ink/60">{items.length}</span>
        <span className="text-xs text-indigo-ink/50">{hint}</span>
      </div>
      {items.length ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {items.map((y, i) => <YogaCard key={y.name + i} y={y} />)}
        </div>
      ) : (
        <div className="text-xs text-indigo-ink/45">{empty}</div>
      )}
    </div>
  );
}

export default function YogasTab({ k }: { k: Kundali }) {
  const T = useT();
  const a = k.yoga_assessment;
  if (!a) {
    return <div className="card p-6 text-sm text-indigo-ink/60">{T.t("yogas.notAvailable")}</div>;
  }
  const { yogas, doshas } = a;

  return (
    <div className="space-y-8">
      <section className="space-y-6">
        <Group title={T.termLabel("label", "Active Now")} hint={T.t("yogas.activeNowHint")}
          items={yogas.active_now} empty={T.t("yogas.activeNowEmpty")} />
        <Group title={T.termLabel("label", "Strong — Awaiting Season")} hint={T.t("yogas.strongHint")}
          items={yogas.strong_awaiting} empty={T.t("yogas.none")} />
        <Group title={T.termLabel("label", "Softened — Awaiting Season")} hint={T.t("yogas.softenedHint")}
          items={yogas.softened_awaiting} empty={T.t("yogas.none")} />
      </section>

      <section className="card space-y-4 p-5">
        <div className="flex items-center gap-2">
          <AlertTriangle size={16} className="text-saffron" />
          <h3 className="font-serif text-lg text-indigo-night">{T.t("yogas.doshasToNote")}</h3>
        </div>
        {doshas.to_note.length ? (
          <div className="grid gap-4 md:grid-cols-2">
            {doshas.to_note.map((y, i) => <DoshaCard key={y.name + i} y={y} />)}
          </div>
        ) : (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800">
            <ShieldCheck size={13} /> {T.t("yogas.noDoshas")}
          </span>
        )}
        <details className="rounded-lg border border-gold-pale/70 bg-ivory-50 p-3" open={false}>
          <summary className="cursor-pointer text-xs font-semibold text-indigo-night">
            {T.t("yogas.cancelledSummary", { n: doshas.cancelled.length })}
          </summary>
          {doshas.cancelled.length ? (
            <ul className="mt-2 space-y-2 text-sm text-indigo-ink/75">
              {doshas.cancelled.map((y, i) => (
                <li key={y.name + i}>
                  <span className="font-semibold text-indigo-night">{T.yogaLabel(y.name)}</span>
                  {T.t("yogas.cancelledBecause", { reasons: (y.cancel_reasons ?? []).join("; ") })}
                  {y.cancel_rule_note && <span className="text-xs text-indigo-ink/50"> {y.cancel_rule_note}</span>}
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-xs text-indigo-ink/55">{T.t("yogas.noCancelled")}</p>
          )}
        </details>
      </section>

      <p className="text-xs leading-relaxed text-indigo-ink/45">
        {a.rules} {T.t("yogas.footer", { baadhaka: T.term("planet", a.baadhaka) })}
      </p>
    </div>
  );
}
