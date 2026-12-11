"use client";

import { useState } from "react";
import { Info } from "lucide-react";
import type { Kundali, NarayanaDasa } from "@/lib/types";
import { PLANET_COLOR } from "@/lib/astro";

const th = "border-b border-gold-pale/70 px-2.5 py-2 text-left text-[10px] font-semibold uppercase tracking-wide text-indigo-ink/55";
const pad = "px-2.5 py-1.5 tabular-nums";
const td = `${pad} text-indigo-ink/80`;
const row = "border-b border-gold-pale/40 last:border-0 even:bg-ivory-50/60";
const now = "!bg-amber-50 font-semibold";

function PlanetName({ p }: { p: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 font-medium text-indigo-night">
      <span className="h-2 w-2 rounded-full" style={{ backgroundColor: PLANET_COLOR[p] ?? "#1e1b4b" }} />
      {p}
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

function Flags({ f }: { f: string[] }) {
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
          {x}
        </span>
      ))}
    </span>
  );
}

const d = (iso: string) => iso.slice(0, 10);

export default function JaiminiTab({ k }: { k: Kundali }) {
  const j = k.jaimini;
  const periods = j?.narayana_dasa.periods ?? [];
  const current = periods.findIndex((p) => p.is_current);
  const [sel, setSel] = useState<number>(Math.max(0, current));
  if (!j) {
    return <div className="card p-6 text-sm text-indigo-ink/60">Jaimini data is not available for this chart.</div>;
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
          <h3 className="mb-1 font-serif text-lg text-indigo-night">Chara Karakas</h3>
          <p className="mb-3 text-xs text-indigo-ink/55">
            Eight planets ranked by degrees travelled in their sign (Rahu counted from the sign&apos;s end).
          </p>
          <Table head={["Karaka", "Planet", "Advancement", "Signifies"]}>
            {j.chara_karakas.map((c) => (
              <tr key={c.symbol} className={row}>
                <td className={td}><span className="font-semibold text-indigo-night">{c.symbol}</span> {c.karaka}</td>
                <td className={td}><PlanetName p={c.planet} /></td>
                <td className={td}>{c.advancement.toFixed(2)}°</td>
                <td className={td}>{c.signifies}</td>
              </tr>
            ))}
          </Table>
          <p className="mt-3 text-[11px] text-indigo-ink/65">
            <span className="font-semibold text-indigo-night">Karakamsa:</span> {km.sign} (Atma Karaka {km.atmakaraka}&apos;s
            navamsha), house {km.house_in_d9} of D9; occupants {km.d9_occupants.join(", ") || "none"}. 12th from Karakamsa
            ({km.twelfth_from_karakamsa}): {km.twelfth_occupants.join(", ") || "empty"}.
          </p>
        </div>

        <div className="card p-5">
          <h3 className="mb-1 font-serif text-lg text-indigo-night">Arudha Padas</h3>
          <p className="mb-3 text-xs text-indigo-ink/55">How the matters of a house are seen by the world. Sign (house from that chart&apos;s Lagna).</p>
          <Table head={["Pada", ...charts]}>
            {pads.map((p) => (
              <tr key={p} className={row}>
                <td className={td}>
                  <span className="font-semibold text-indigo-night">{p}</span>
                  <div className="text-[10px] text-indigo-ink/50">{ap.D1[p].signifies}</div>
                </td>
                {charts.map((c) => (
                  <td key={c} className={td}>{ap[c][p].sign} ({ap[c][p].house})</td>
                ))}
              </tr>
            ))}
          </Table>
          <p className="mt-3 text-[11px] text-indigo-ink/65">
            AL in D1 holds {al.occupants?.join(", ") || "no planet"}.{" "}
            {Object.entries(al.houses_from_al ?? {}).map(([h, ps]) => `${h} from AL: ${ps.join(", ") || "empty"}`).join(" · ")}
          </p>
        </div>
      </div>

      <div className="card p-5">
        <h3 className="mb-1 font-serif text-lg text-indigo-night">Special Lagnas &amp; Yogada</h3>
        <p className="mb-3 text-xs text-indigo-ink/55">
          Sunrise {sl.sunrise_local.replace("T", " ")} (upper limb), Sun at {sl.sun_at_sunrise.toFixed(2)}°,{" "}
          {sl.minutes_from_sunrise.toFixed(1)} minutes before birth.
        </p>
        <div className="grid gap-6 lg:grid-cols-2">
          <Table head={["Lagna", "Position", "House", "Signifies"]}>
            {(["HL", "GL", "SL"] as const).map((key) => (
              <tr key={key} className={row}>
                <td className={`${td} font-semibold text-indigo-night`}>{key}</td>
                <td className={td}>{sl[key].sign} {sl[key].degree.toFixed(2)}°</td>
                <td className={td}>{sl[key].house}</td>
                <td className={td}>{sl[key].signifies}</td>
              </tr>
            ))}
          </Table>
          <div className="space-y-3 text-xs">
            {([
              ["Wealth Yogada (HL and Lagna)", y.wealth_HL, y.wealth_HL_note],
              ["Power Yogada (GL and Lagna)", y.power_GL, y.power_GL_note],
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
                  <div className="text-indigo-ink/55">None.</div>
                )}
                {note && <div className="mt-1 text-[11px] text-indigo-ink/50">{note}</div>}
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="card p-5">
        <h3 className="mb-1 font-serif text-lg text-indigo-night">Narayana Dasa</h3>
        <p className="mb-3 text-xs text-indigo-ink/55">
          Starts from <span className="font-semibold text-indigo-night">{nd.seed}</span> ({nd.seed_is}), running {nd.direction}.
          {nd.current && (
            <> Now: <span className="font-semibold text-indigo-night">{nd.current.dasa}</span> dasa,{" "}
              <span className="font-semibold text-indigo-night">{nd.current.antardasha}</span> antardasha.</>
          )}{" "}
          Select a dasa to see its antardashas.
        </p>
        <div className="grid gap-6 lg:grid-cols-[3fr_2fr]">
          <Table head={["Dasa", "House", "Years", "Cycle", "From", "To", "Flags"]}>
            {periods.map((p, i) => (
              <tr
                key={i}
                onClick={() => setSel(i)}
                className={`${row} cursor-pointer hover:bg-ivory-100 ${p.is_current ? now : ""} ${
                  i === sel ? "outline outline-1 -outline-offset-1 outline-gold" : ""
                }`}
              >
                <td className={`${td} font-medium text-indigo-night`}>{p.sign}</td>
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
              <div className="mb-2 text-xs font-semibold text-indigo-night">Antardashas of the {chosen.sign} dasa</div>
              <Table head={["Sign", "From", "To", "Flags"]}>
                {chosen.antardashas.map((a, i) => (
                  <tr key={i} className={`${row} ${a.is_current ? now : ""}`}>
                    <td className={`${td} font-medium text-indigo-night`}>{a.sign}</td>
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
          {j.note} Flags: the dasa sign holds (green) or rasi-aspects the arudha or lagna named. {y.rule}
        </span>
      </div>
    </div>
  );
}
