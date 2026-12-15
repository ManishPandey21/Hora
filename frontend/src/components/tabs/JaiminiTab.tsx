"use client";

import { useState } from "react";
import { Info } from "lucide-react";
import type { Kundali, NarayanaDasa } from "@/lib/types";
import { PLANET_COLOR } from "@/lib/astro";
import { useT, type Translator } from "@/i18n";
import { birthWall, localClock, localWall } from "@/lib/birthZone";

const th = "border-b border-gold-pale/70 px-2.5 py-2 text-left text-[10px] font-semibold uppercase tracking-wide text-indigo-ink/55";
const pad = "px-2.5 py-1.5 tabular-nums";
const td = `${pad} text-indigo-ink/80`;
const row = "border-b border-gold-pale/40 last:border-0 even:bg-ivory-50/60";
const now = "!bg-amber-50 font-semibold";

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

// "A10 in sign" / "UL aspected": the arudha/lagna name stays, the suffix goes through the glossary.
const FLAG_SUFFIXES = ["in sign", "aspected"];
const flagText = (T: Translator, x: string) => {
  for (const sfx of FLAG_SUFFIXES) {
    if (x.endsWith(` ${sfx}`)) return `${x.slice(0, -sfx.length - 1)} ${T.term("label", sfx)}`;
  }
  return x;
};

function Flags({ f }: { f: string[] }) {
  const T = useT();
  if (!f.length) return <span className="text-indigo-ink/35">–</span>;
  return (
    <span className="flex flex-wrap gap-1">
      {f.map((x) => (
        <span
          key={x}
          className={`rounded-full px-1.5 py-0.5 text-[10px] font-semibold ${
            x.endsWith("in sign") ? "bg-emerald-100 text-emerald-800" : "bg-ivory-100 text-indigo-ink/70"
          }`}
        >
          {flagText(T, x)}
        </span>
      ))}
    </span>
  );
}

export default function JaiminiTab({ k }: { k: Kundali }) {
  const T = useT();
  const d = (iso: string) => T.date(birthWall(iso, k.meta), { utc: true });
  const j = k.jaimini;
  const periods = j?.narayana_dasa.periods ?? [];
  const current = periods.findIndex((p) => p.is_current);
  const [sel, setSel] = useState<number>(Math.max(0, current));
  if (!j) {
    return <div className="card p-6 text-sm text-indigo-ink/60">{T.t("timing.jaiminiUnavailable")}</div>;
  }
  const km = j.karakamsa;
  const ap = j.arudha_padas;
  const charts = Object.keys(ap) as (keyof typeof ap)[];
  const pads = Object.keys(ap.D1) as (keyof typeof ap.D1)[];
  const al = ap.D1.AL;
  const sl = j.special_lagnas;
  const y = j.yogada;
  const nd = j.narayana_dasa;
  const chosen: NarayanaDasa | undefined = periods[sel];

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card p-5">
          <h3 className="mb-1 font-serif text-lg text-indigo-night">{T.t("timing.jaiminiCharaKarakas")}</h3>
          <p className="mb-3 text-xs text-indigo-ink/55">
            {T.t("timing.jaiminiCharaKarakasIntro")}
          </p>
          <Table head={[T.t("timing.colKaraka"), T.t("timing.colPlanet"), T.t("timing.colAdvancement"), T.t("timing.colSignifies")]}>
            {j.chara_karakas.map((c) => (
              <tr key={c.symbol} className={row}>
                <td className={td}><span className="font-semibold text-indigo-night">{c.symbol}</span> {T.term("karaka", c.karaka)}</td>
                <td className={td}><PlanetName p={c.planet} /></td>
                <td className={td}>{c.advancement.toFixed(2)}°</td>
                <td className={td}>{c.signifies}</td>
              </tr>
            ))}
          </Table>
          <p className="mt-3 text-[11px] text-indigo-ink/65">
            <span className="font-semibold text-indigo-night">{T.term("term", "Karakamsa")}:</span>{" "}
            {T.t("timing.jaiminiKarakamsaText", {
              sign: T.term("sign", km.sign),
              ak: T.term("planet", km.atmakaraka),
              house: km.house_in_d9,
              occupants: km.d9_occupants.map((x) => T.term("planet", x)).join(", ") || T.t("timing.none"),
              twelfth: T.term("sign", km.twelfth_from_karakamsa),
              twelfthOccupants: km.twelfth_occupants.map((x) => T.term("planet", x)).join(", ") || T.t("timing.empty"),
            })}
          </p>
        </div>

        <div className="card p-5">
          <h3 className="mb-1 font-serif text-lg text-indigo-night">{T.t("timing.jaiminiArudhaPadas")}</h3>
          <p className="mb-3 text-xs text-indigo-ink/55">{T.t("timing.jaiminiArudhaIntro")}</p>
          <Table head={[T.t("timing.colPada"), ...charts]}>
            {pads.map((p) => (
              <tr key={p} className={row}>
                <td className={td}>
                  <span className="font-semibold text-indigo-night">{p}</span>
                  <div className="text-[10px] text-indigo-ink/50">{ap.D1[p].signifies}</div>
                </td>
                {charts.map((c) => (
                  <td key={c} className={td}>{T.term("sign", ap[c][p].sign)} ({ap[c][p].house})</td>
                ))}
              </tr>
            ))}
          </Table>
          <p className="mt-3 text-[11px] text-indigo-ink/65">
            {T.t("timing.jaiminiAlHolds", { planets: al.occupants?.map((x) => T.term("planet", x)).join(", ") || T.t("timing.jaiminiNoPlanet") })}{" "}
            {Object.entries(al.houses_from_al ?? {})
              .map(([h, ps]) =>
                T.t("timing.jaiminiFromAl", { h, planets: ps.map((x) => T.term("planet", x)).join(", ") || T.t("timing.empty") }),
              )
              .join(" · ")}
          </p>
        </div>
      </div>

      <div className="card p-5">
        <h3 className="mb-1 font-serif text-lg text-indigo-night">{T.t("timing.jaiminiSpecialLagnas")}</h3>
        <p className="mb-3 text-xs text-indigo-ink/55">
          {T.t("timing.jaiminiSunrise", {
            time: `${T.date(localWall(sl.sunrise_local), { utc: true })}, ${localClock(sl.sunrise_local)}`,
            deg: sl.sun_at_sunrise.toFixed(2),
            minutes: sl.minutes_from_sunrise.toFixed(1),
          })}
        </p>
        <div className="grid gap-6 lg:grid-cols-2">
          <Table head={[T.term("term", "Lagna"), T.t("timing.colPosition"), T.t("timing.colHouse"), T.t("timing.colSignifies")]}>
            {(["HL", "GL", "SL"] as const).map((key) => (
              <tr key={key} className={row}>
                <td className={`${td} font-semibold text-indigo-night`}>{key}</td>
                <td className={td}>{T.term("sign", sl[key].sign)} {sl[key].degree.toFixed(2)}°</td>
                <td className={td}>{sl[key].house}</td>
                <td className={td}>{sl[key].signifies}</td>
              </tr>
            ))}
          </Table>
          <div className="space-y-3 text-xs">
            {([
              [T.t("timing.jaiminiWealthYogada"), y.wealth_HL, y.wealth_HL_note],
              [T.t("timing.jaiminiPowerYogada"), y.power_GL, y.power_GL_note],
            ] as const).map(([title, rows, note]) => (
              <div key={title}>
                <div className="mb-1 font-semibold text-indigo-night">{title}</div>
                {rows.length ? (
                  <ul className="space-y-0.5">
                    {rows.map((r) => (
                      <li key={r.planet} className="text-indigo-ink/75">
                        <PlanetName p={r.planet} /> <span className="text-indigo-ink/55">{r.basis}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <div className="text-indigo-ink/55">{T.t("timing.jaiminiNone")}</div>
                )}
                {note && <div className="mt-1 text-[11px] text-indigo-ink/50">{note}</div>}
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="card p-5">
        <h3 className="mb-1 font-serif text-lg text-indigo-night">{T.t("timing.jaiminiNarayanaDasa")}</h3>
        <p className="mb-3 text-xs text-indigo-ink/55">
          {T.t("timing.jaiminiStartsFrom")} <span className="font-semibold text-indigo-night">{T.term("sign", nd.seed)}</span>{" "}
          {T.t("timing.jaiminiSeedRunning", { seedIs: T.term("label", nd.seed_is), direction: T.term("label", nd.direction) })}
          {nd.current && (
            <> {T.t("timing.jaiminiNow")} <span className="font-semibold text-indigo-night">{T.term("sign", nd.current.dasa)}</span>{" "}
              {T.t("timing.jaiminiDasaSuffix")}{" "}
              <span className="font-semibold text-indigo-night">{nd.current.antardasha && T.term("sign", nd.current.antardasha)}</span>{" "}
              {T.t("timing.jaiminiAntardashaSuffix")}</>
          )}{" "}
          {T.t("timing.jaiminiSelectDasa")}
        </p>
        <div className="grid gap-6 lg:grid-cols-[3fr_2fr]">
          <Table head={[
              T.t("timing.colDasa"),
              T.t("timing.colHouse"),
              T.t("timing.colYears"),
              T.t("timing.colCycle"),
              T.t("timing.colFrom"),
              T.t("timing.colTo"),
              T.t("timing.colFlags"),
            ]}>
            {periods.map((p, i) => (
              <tr
                key={i}
                onClick={() => setSel(i)}
                className={`${row} cursor-pointer hover:bg-ivory-100 ${p.is_current ? now : ""} ${
                  i === sel ? "outline outline-1 -outline-offset-1 outline-gold" : ""
                }`}
              >
                <td className={`${td} font-medium text-indigo-night`}>{T.termLabel("sign", p.sign)}</td>
                <td className={td}>{p.house_from_lagna}</td>
                <td className={td}>{p.years}</td>
                <td className={td}>{p.cycle}</td>
                <td className={`${td} whitespace-nowrap`}>{d(p.start)}</td>
                <td className={`${td} whitespace-nowrap`}>{d(p.end)}</td>
                <td className={td}><Flags f={p.flags} /></td>
              </tr>
            ))}
          </Table>
          {chosen && (
            <div>
              <div className="mb-2 text-xs font-semibold text-indigo-night">{T.t("timing.jaiminiAntardashasOf", { sign: T.term("sign", chosen.sign) })}</div>
              <Table head={[T.t("timing.colSign"), T.t("timing.colFrom"), T.t("timing.colTo"), T.t("timing.colFlags")]}>
                {chosen.antardashas.map((a, i) => (
                  <tr key={i} className={`${row} ${a.is_current ? now : ""}`}>
                    <td className={`${td} font-medium text-indigo-night`}>{T.termLabel("sign", a.sign)}</td>
                    <td className={`${td} whitespace-nowrap`}>{d(a.start)}</td>
                    <td className={`${td} whitespace-nowrap`}>{d(a.end)}</td>
                    <td className={td}><Flags f={a.flags} /></td>
                  </tr>
                ))}
              </Table>
            </div>
          )}
        </div>
      </div>

      <div className="flex items-start gap-2 rounded-xl border border-gold-pale/70 bg-ivory-50 p-4 text-[11px] leading-relaxed text-indigo-ink/65">
        <Info size={14} className="mt-0.5 shrink-0 text-gold" />
        <span>
          {j.note} {T.t("timing.jaiminiFlagsNote")} {y.rule}
        </span>
      </div>
    </div>
  );
}
