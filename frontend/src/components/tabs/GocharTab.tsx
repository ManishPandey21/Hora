"use client";

import { Info, Check, X } from "lucide-react";
import type { Kundali } from "@/lib/types";
import { PLANET_COLOR } from "@/lib/astro";
import { useT, type Translator } from "@/i18n";
import { localWall } from "@/lib/birthZone";

/** A birth-place calendar date from the engine, as the reader's format. */
const day = (T: Translator, s: string) => T.date(localWall(s), { utc: true });

const th = "border-b border-gold-pale/70 px-2.5 py-2 text-left text-[10px] font-semibold uppercase tracking-wide text-indigo-ink/55";
const pad = "px-2.5 py-1.5 tabular-nums";
const td = `${pad} text-indigo-ink/80`;
const favCls = (ok: boolean) => `${pad} font-semibold ${ok ? "text-emerald-700" : "text-saffron"}`;
const row = "border-b border-gold-pale/40 last:border-0 even:bg-ivory-50/60";

const VERDICT: Record<string, string> = {
  good: "bg-emerald-100 text-emerald-800",
  "mildly good": "bg-emerald-50 text-emerald-700",
  mitigated: "bg-amber-50 text-amber-800",
  mixed: "bg-amber-50 text-amber-800",
  difficult: "bg-orange-100 text-saffron",
};

// Short Sade Sati phase names, keyed by the first word of the engine's phase id.
const PHASE_SHORT = {
  Rising: "timing.gocharPhaseRising",
  Peak: "timing.gocharPhasePeak",
  Setting: "timing.gocharPhaseSetting",
} as const;

function PlanetName({ p }: { p: string }) {
  const T = useT();
  return (
    <span className="inline-flex items-center gap-1.5 font-medium text-indigo-night">
      <span className="h-2 w-2 rounded-full" style={{ backgroundColor: PLANET_COLOR[p] ?? "#1e1b4b" }} />
      {T.termLabel("planet", p)}
    </span>
  );
}

function Table({ head, children }: { head: string[]; children: React.ReactNode }) {
  return (
    <div className="overflow-x-auto rounded-lg border border-gold-pale/70">
      <table className="w-full border-collapse text-xs">
        <thead className="bg-ivory-100">
          <tr>{head.map((h) => <th key={h} className={th}>{h}</th>)}</tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

const span = (T: Translator) => (w: { from: string | null; to: string | null }) =>
  `${w.from ? day(T, w.from) : T.t("timing.gocharBeforeBirth")} → ${w.to ? day(T, w.to) : T.t("timing.gocharLater")}`;

export default function GocharTab({ k }: { k: Kundali }) {
  const T = useT();
  const g = k.gochar;
  if (!g) {
    return <div className="card p-6 text-sm text-indigo-ink/60">{T.t("timing.gocharUnavailable")}</div>;
  }
  const sat = g.saturn;
  const sp = span(T);
  const none = T.term("label", "none");
  const phaseShort = (phase: string) => {
    const first = phase.split(" ")[0];
    const key = PHASE_SHORT[first as keyof typeof PHASE_SHORT];
    return key ? T.t(key) : first;
  };

  return (
    <div className="space-y-6">
      <div className="card p-5">
        <h3 className="mb-1 font-serif text-lg text-indigo-night">{T.t("timing.gocharTitle", { date: day(T, g.as_of) })}</h3>
        <p className="mb-3 text-xs text-indigo-ink/55">
          {T.t("timing.gocharIntro", { sign: T.term("sign", g.reference.moon_sign) })}
        </p>
        <Table
          head={[
            T.t("timing.colPlanet"),
            T.t("timing.colTransit"),
            T.t("timing.colFromMoon"),
            T.t("timing.colFromLagna"),
            T.t("timing.colClassicalVedha"),
            T.t("timing.colOwnBav"),
            T.t("timing.colSav"),
            T.t("timing.colKakshya"),
            T.t("timing.colVerdict"),
          ]}
        >
          {g.planets.map((p) => (
            <tr key={p.planet} className={row}>
              <td className={td}><PlanetName p={p.planet} /></td>
              <td className={td}>{T.term("sign", p.sign)} {p.degree.toFixed(2)}°{p.retrograde ? " R" : ""}</td>
              <td className={favCls(p.favourable_house)}>{p.house_from_moon}</td>
              <td className={td}>{p.house_from_lagna}</td>
              <td className={td}>
                {T.term("label", p.classical)}
                {p.vedha_by.length > 0 && (
                  <span className="text-indigo-ink/50">
                    {" "}
                    {T.t("timing.gocharVedhaBy", { planets: p.vedha_by.map((x) => T.term("planet", x)).join(", ") })}
                  </span>
                )}
              </td>
              <td className={td}>{p.bav_bindus ?? "–"}{p.bav_grade && <span className="text-indigo-ink/50"> {T.term("label", p.bav_grade)}</span>}</td>
              <td className={`${pad} ${p.sav >= 28 ? "text-emerald-700" : p.sav < 25 ? "text-saffron" : "text-indigo-ink/80"}`}>{p.sav}</td>
              <td className={td}>
                {p.kakshya_lord ? (
                  <span className="inline-flex items-center gap-1">
                    {T.term("planet", p.kakshya_lord)}
                    {p.kakshya_bindu ? <Check size={12} className="text-emerald-600" /> : <X size={12} className="text-saffron" />}
                  </span>
                ) : "–"}
              </td>
              <td className={td}>
                <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${VERDICT[p.verdict] ?? ""}`}>{T.term("label", p.verdict)}</span>
              </td>
            </tr>
          ))}
        </Table>
        <p className="mt-2 text-[11px] text-indigo-ink/55">
          {T.t("timing.gocharDoubleTransit")}{" "}
          <span className="font-semibold text-indigo-night">
            {g.double_transit_houses.length
              ? T.t("timing.gocharHouseList", { houses: g.double_transit_houses.join(", ") })
              : none}
          </span>
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card p-5">
          <h3 className="mb-1 font-serif text-lg text-indigo-night">{T.t("timing.gocharSaturnCycles")}</h3>
          <p className="mb-3 text-xs text-indigo-ink/55">
            {T.t("timing.gocharNow")} <span className="font-semibold text-indigo-night">{T.term("label", sat.status)}</span>{" "}
            {T.t("timing.gocharSaturnInHouse", { house: sat.house_from_moon })}
          </p>
          <Table head={[T.term("term", "Sade Sati"), T.t("timing.colSadeSatiPhases")]}>
            {sat.sade_sati.map((w, i) => (
              <tr key={i} className={`${row} ${w.current ? "!bg-amber-50 font-semibold" : ""}`}>
                <td className={`${td} whitespace-nowrap`}>{sp(w)}</td>
                <td className={td}>
                  {w.phases.map((ph) => (
                    <div key={ph.phase} className="whitespace-nowrap" title={T.term("label", ph.phase)}>{phaseShort(ph.phase)}: {ph.from ? day(T, ph.from) : T.t("timing.gocharBeforeBirth")} → {ph.to ? day(T, ph.to) : T.t("timing.gocharLater")}</div>
                  ))}
                </td>
              </tr>
            ))}
          </Table>
          <div className="mt-3 space-y-1 text-[11px] text-indigo-ink/65">
            <div><span className="font-semibold">{T.t("timing.gocharKantakaLabel")}</span> {sat.kantaka_shani.map(sp).join(" · ") || none}</div>
            <div><span className="font-semibold">{T.t("timing.gocharAshtamaLabel")}</span> {sat.ashtama_shani.map(sp).join(" · ") || none}</div>
          </div>
        </div>

        <div className="card p-5">
          <h3 className="mb-3 font-serif text-lg text-indigo-night">{T.t("timing.gocharUpcoming")}</h3>
          <Table
            head={[
              T.t("timing.colDate"),
              T.t("timing.colPlanet"),
              T.t("timing.colEnters"),
              T.t("timing.colFromMoon"),
              T.t("timing.colOwnBav"),
              T.t("timing.colSav"),
            ]}
          >
            {g.upcoming_ingresses.map((u, i) => (
              <tr key={i} className={row}>
                <td className={`${td} whitespace-nowrap`}>{day(T, u.date)}</td>
                <td className={td}><PlanetName p={u.planet} /></td>
                <td className={td}>{T.termLabel("sign", u.sign)}</td>
                <td className={favCls(u.favourable_house)}>{u.house_from_moon}</td>
                <td className={td}>{u.bav_bindus ?? "–"}</td>
                <td className={td}>{u.sav}</td>
              </tr>
            ))}
          </Table>
        </div>
      </div>

      <div className="flex items-start gap-2 rounded-xl border border-gold-pale/70 bg-ivory-50 p-4 text-[11px] leading-relaxed text-indigo-ink/65">
        <Info size={14} className="mt-0.5 shrink-0 text-gold" />
        <span>
          {g.conventions} {T.t("timing.gocharVerdictNote")}
        </span>
      </div>
    </div>
  );
}
