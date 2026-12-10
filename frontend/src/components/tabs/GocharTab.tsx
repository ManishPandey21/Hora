"use client";

import { Info, Check, X } from "lucide-react";
import type { Kundali } from "@/lib/types";
import { PLANET_COLOR } from "@/lib/astro";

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

const span = (w: { from: string | null; to: string | null }) => `${w.from ?? "before birth"} → ${w.to ?? "later"}`;

export default function GocharTab({ k }: { k: Kundali }) {
  const g = k.gochar;
  if (!g) {
    return <div className="card p-6 text-sm text-indigo-ink/60">Transit data is not available for this chart.</div>;
  }
  const sat = g.saturn;

  return (
    <div className="space-y-6">
      <div className="card p-5">
        <h3 className="mb-1 font-serif text-lg text-indigo-night">Current Transits (Gochar) on {g.as_of}</h3>
        <p className="mb-3 text-xs text-indigo-ink/55">
          Counted from the natal Moon ({g.reference.moon_sign}) with Vedha, and judged by Ashtakavarga: the planet&apos;s own natal
          bindus in the sign it is transiting (4+ helpful), the sign&apos;s SAV, and whether its Kakshya lord gave a bindu.
        </p>
        <Table head={["Planet", "Transit", "From Moon", "From Lagna", "Classical (Vedha)", "Own BAV", "SAV", "Kakshya", "Verdict"]}>
          {g.planets.map((p) => (
            <tr key={p.planet} className={row}>
              <td className={td}><PlanetName p={p.planet} /></td>
              <td className={td}>{p.sign} {p.degree.toFixed(2)}°{p.retrograde ? " R" : ""}</td>
              <td className={favCls(p.favourable_house)}>{p.house_from_moon}</td>
              <td className={td}>{p.house_from_lagna}</td>
              <td className={td}>
                {p.classical}
                {p.vedha_by.length > 0 && <span className="text-indigo-ink/50"> by {p.vedha_by.join(", ")}</span>}
              </td>
              <td className={td}>{p.bav_bindus ?? "–"}{p.bav_grade && <span className="text-indigo-ink/50"> {p.bav_grade}</span>}</td>
              <td className={`${pad} ${p.sav >= 28 ? "text-emerald-700" : p.sav < 25 ? "text-saffron" : "text-indigo-ink/80"}`}>{p.sav}</td>
              <td className={td}>
                {p.kakshya_lord ? (
                  <span className="inline-flex items-center gap-1">
                    {p.kakshya_lord}
                    {p.kakshya_bindu ? <Check size={12} className="text-emerald-600" /> : <X size={12} className="text-saffron" />}
                  </span>
                ) : "–"}
              </td>
              <td className={td}>
                <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${VERDICT[p.verdict] ?? ""}`}>{p.verdict}</span>
              </td>
            </tr>
          ))}
        </Table>
        <p className="mt-2 text-[11px] text-indigo-ink/55">
          Double transit (Jupiter and Saturn both occupying or aspecting, from the Lagna):{" "}
          <span className="font-semibold text-indigo-night">
            {g.double_transit_houses.length ? `house ${g.double_transit_houses.join(", ")}` : "none"}
          </span>
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card p-5">
          <h3 className="mb-1 font-serif text-lg text-indigo-night">Saturn Cycles</h3>
          <p className="mb-3 text-xs text-indigo-ink/55">
            Now: <span className="font-semibold text-indigo-night">{sat.status}</span> (Saturn in house {sat.house_from_moon} from the Moon)
          </p>
          <Table head={["Sade Sati", "Phases (Rising 12th · Peak 1st · Setting 2nd from Moon)"]}>
            {sat.sade_sati.map((w, i) => (
              <tr key={i} className={`${row} ${w.current ? "!bg-amber-50 font-semibold" : ""}`}>
                <td className={`${td} whitespace-nowrap`}>{span(w)}</td>
                <td className={td}>
                  {w.phases.map((ph) => (
                    <div key={ph.phase} className="whitespace-nowrap" title={ph.phase}>{ph.phase.split(" ")[0]}: {ph.from} → {ph.to}</div>
                  ))}
                </td>
              </tr>
            ))}
          </Table>
          <div className="mt-3 space-y-1 text-[11px] text-indigo-ink/65">
            <div><span className="font-semibold">Kantaka (Ardhashtama):</span> {sat.kantaka_shani.map(span).join(" · ") || "none"}</div>
            <div><span className="font-semibold">Ashtama Shani:</span> {sat.ashtama_shani.map(span).join(" · ") || "none"}</div>
          </div>
        </div>

        <div className="card p-5">
          <h3 className="mb-3 font-serif text-lg text-indigo-night">Upcoming Sign Changes</h3>
          <Table head={["Date", "Planet", "Enters", "From Moon", "Own BAV", "SAV"]}>
            {g.upcoming_ingresses.map((u, i) => (
              <tr key={i} className={row}>
                <td className={`${td} whitespace-nowrap`}>{u.date}</td>
                <td className={td}><PlanetName p={u.planet} /></td>
                <td className={td}>{u.sign}</td>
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
          {g.conventions} Verdict: favourable with 4+ own bindus = good; favourable with fewer = mildly good; unfavourable with 5+ =
          mitigated; unfavourable with 3 or fewer = difficult; Vedha either way = mixed. Green house numbers are favourable from the Moon.
        </span>
      </div>
    </div>
  );
}
