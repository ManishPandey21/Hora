"use client";

import { useState } from "react";
import { Info } from "lucide-react";
import type { AshtakavargaAnalysis, Kundali } from "@/lib/types";
import { PLANET_COLOR, SIGNS } from "@/lib/astro";
import { useT } from "@/i18n";
import type { UiKey } from "@/i18n/ui/en";

const SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"];
const CONTRIB = [...SEVEN, "Lagna"];
const SIGN_ABBR = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"];

type Mode = "raw" | "trikona" | "ekadhipatya";
const MODES: [Mode, UiKey][] = [
  ["raw", "yogas.modeBindus"],
  ["trikona", "yogas.modeTrikona"],
  ["ekadhipatya", "yogas.modeEkadhipatya"],
];

const th = "border-b border-gold-pale/70 px-2 py-2 text-center text-[10px] font-semibold uppercase tracking-wide text-indigo-ink/55";
const td = "px-2 py-1.5 text-center tabular-nums";

/** The engine's purushartha keys ("Dharma (1, 5, 9)") → UI labels. */
const AIMS: [string, UiKey][] = [
  ["Dharma", "yogas.avDharma"], ["Artha", "yogas.avArtha"], ["Kama", "yogas.avKama"], ["Moksha", "yogas.avMoksha"],
];
const GRADE_TONE: Record<string, string> = {
  favourable: "text-emerald-700", strong: "text-emerald-700", average: "text-indigo-ink/70", weak: "text-amber-700",
};

/** The engine's pre-judged reading of the SAV and each planet's own BAV (values only, nothing computed here). */
function Reading({ a }: { a: AshtakavargaAnalysis }) {
  const T = useT();
  const hs = (xs: number[]) => (xs.length ? xs.join(", ") : "—");
  const aim = (word: string) => Object.entries(a.purushartha).find(([k]) => k.startsWith(word))?.[1];
  const yes = (b: unknown) => (b ? <span className="text-emerald-700">✓</span> : <span className="text-amber-700">✗</span>);
  const checks: [number, number, string][] = [[11, 10, "11th_exceeds_10th"], [10, 12, "10th_exceeds_12th"], [1, 12, "1st_exceeds_12th"]];
  return (
    <div className="card p-5" data-testid="av-reading">
      <h3 className="mb-1 font-serif text-lg text-indigo-night">{T.t("yogas.avReadTitle")}</h3>
      <p className="mb-3 text-xs text-indigo-ink/55">{T.t("yogas.avReadIntro")}</p>
      <div className="grid gap-4 text-xs md:grid-cols-3">
        <div className="space-y-1">
          <div><span className="font-semibold text-indigo-night">{T.t("yogas.avStrongest")}:</span> {hs(a.strongest_houses)}</div>
          <div><span className="font-semibold text-indigo-night">{T.t("yogas.avWeakest")}:</span> {hs(a.weakest_houses)}</div>
          <div><span className="font-semibold text-indigo-night">{T.t("yogas.avFavourable")}:</span> {hs(a.favourable_houses)}</div>
          <div><span className="font-semibold text-indigo-night">{T.t("yogas.avWeakList")}:</span> {hs(a.weak_houses)}</div>
        </div>
        <div className="space-y-1">
          <div className="font-semibold text-indigo-night">{T.t("yogas.avPurushartha")}</div>
          {AIMS.map(([w, key]) => (
            <div key={w} className="flex justify-between gap-3"><span>{T.t(key)}</span><span className="tabular-nums">{aim(w) ?? "—"}</span></div>
          ))}
        </div>
        <div className="space-y-1">
          <div className="font-semibold text-indigo-night">{T.t("yogas.avChecks")}</div>
          {checks.map(([x, y, key]) => (
            <div key={key} className="flex justify-between gap-3"><span>{T.t("yogas.avExceeds", { a: x, b: y })}</span>{yes(a.checks[key])}</div>
          ))}
          <div className="flex justify-between gap-3"><span>{T.t("yogas.avKendra")}</span><span className="tabular-nums">{String(a.checks.kendra_total)}</span></div>
          <div className="flex justify-between gap-3"><span>{T.t("yogas.avTrikona")}</span><span className="tabular-nums">{String(a.checks.trikona_total)}</span></div>
          <div className="flex justify-between gap-3"><span>{T.t("yogas.avDusthana")}</span><span className="tabular-nums">{String(a.checks.dusthana_total)}</span></div>
        </div>
      </div>
      <div className="mt-4 overflow-x-auto rounded-lg border border-gold-pale/70">
        <table className="w-full border-collapse text-xs">
          <thead className="bg-ivory-100">
            <tr>
              <th className={`${th} text-left`}>{T.t("yogas.colPlanet")}</th>
              <th className={th}>{T.t("yogas.avColHouse")}</th>
              <th className={th}>{T.t("yogas.avColOwn")}</th>
              <th className={th}>{T.t("yogas.avColGrade")}</th>
              <th className={th}>{T.t("yogas.avColSav")}</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(a.planets).map(([p, x]) => (
              <tr key={p} className="border-b border-gold-pale/40 last:border-0 even:bg-ivory-50/60">
                <td className="px-2 py-1.5"><PlanetName p={p} /></td>
                <td className={td}>{x.house}</td>
                <td className={td}>{x.bindus_in_own_sign}</td>
                <td className={`${td} capitalize ${GRADE_TONE[x.grade] ?? ""}`}>{T.term("label", x.grade)}</td>
                <td className={td}>{x.sav_of_house}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/** BAV cell shading: 5+ bindus strong, 0-2 weak (out of 8). */
function bavTone(n: number, mode: Mode) {
  if (mode !== "raw") return n === 0 ? "text-indigo-ink/30" : "text-indigo-night";
  if (n >= 5) return "bg-emerald-50 font-semibold text-emerald-700";
  if (n <= 2) return "bg-orange-50 text-saffron";
  return "text-indigo-ink/80";
}

/** SAV shading: 28+ favourable, below 25 weak (average is 28). */
function savTone(n: number) {
  if (n >= 28) return "bg-emerald-100 font-bold text-emerald-800";
  if (n < 25) return "bg-orange-100 font-bold text-saffron";
  return "font-bold text-indigo-night";
}

function PlanetName({ p }: { p: string }) {
  const T = useT();
  return (
    <span className="inline-flex items-center gap-1.5 font-medium text-indigo-night">
      <span className="h-2 w-2 rounded-full" style={{ backgroundColor: PLANET_COLOR[p] ?? "#1e1b4b" }} />
      {T.termLabel(p === "Lagna" ? "term" : "planet", p)}
    </span>
  );
}

export default function AshtakavargaTab({ k }: { k: Kundali }) {
  const T = useT();
  const av = k.ashtakavarga;
  const [mode, setMode] = useState<Mode>("raw");
  const [prastara, setPrastara] = useState<string>("Sun");
  if (!av) {
    return <div className="card p-6 text-sm text-indigo-ink/60">{T.t("yogas.avNotAvailable")}</div>;
  }
  const houseSign = (h: number) => (av.lagna_sign + h) % 12;
  const signAbbr = (i: number) => (T.lang === "en" ? SIGN_ABBR[i] : T.term("sign", SIGNS[i]));
  const occupants: Record<number, string[]> = {};
  k.planets.forEach((p) => {
    (occupants[p.sign_index] ??= []).push(T.lang === "en" ? p.name.slice(0, 2) : T.term("planet_abbr", p.name));
  });

  const row = (p: string): number[] => {
    const b = av.bav[p];
    const bySign = mode === "raw" ? b.by_sign : mode === "trikona" ? b.trikona_shodhita : b.ekadhipatya_shodhita;
    return Array.from({ length: 12 }, (_, h) => bySign[houseSign(h)]);
  };

  const lagnaRow = (): number[] | null => {
    const b = av.lagna_bav;
    if (!b) return null;
    const bySign = mode === "raw" ? b.by_sign : mode === "trikona" ? b.trikona_shodhita : b.ekadhipatya_shodhita;
    return Array.from({ length: 12 }, (_, h) => bySign[houseSign(h)]);
  };
  // The SAV row follows the view: raw, or the sum of the seven reduced BAVs.
  const savRow: { byHouse: number[]; total: number } | null =
    mode === "raw"
      ? { byHouse: av.sav.by_house, total: av.sav.total }
      : mode === "trikona" && av.sav.trikona_by_house
        ? { byHouse: av.sav.trikona_by_house, total: av.sav.trikona_total ?? 0 }
        : mode === "ekadhipatya" && av.sav.ekadhipatya_by_house
          ? { byHouse: av.sav.ekadhipatya_by_house, total: av.sav.ekadhipatya_total ?? 0 }
          : null;
  const lr = lagnaRow();

  const pr = prastara === "Lagna" && av.lagna_bav ? av.lagna_bav : av.bav[prastara];

  return (
    <div className="space-y-6">
      <div className="card p-5">
        <div className="mb-3 flex flex-wrap items-end justify-between gap-3">
          <div>
            <h3 className="font-serif text-lg text-indigo-night">{T.t("yogas.avTitle")}</h3>
            <p className="text-xs text-indigo-ink/55">
              {T.t("yogas.avIntro")}
            </p>
          </div>
          <div className="inline-flex overflow-hidden rounded-lg border border-gold-pale text-xs print:hidden">
            {MODES.map(
              ([m, l]) => (
                <button
                  key={m}
                  onClick={() => setMode(m)}
                  className={`px-3 py-1.5 ${mode === m ? "bg-indigo-night text-white" : "bg-white text-indigo-ink/70 hover:bg-ivory-100"}`}
                >
                  {T.t(l)}
                </button>
              ),
            )}
          </div>
        </div>
        <div className="overflow-x-auto rounded-lg border border-gold-pale/70">
          <table className="w-full table-fixed border-collapse text-xs">
            <colgroup><col className="w-24" /></colgroup>
            <thead className="bg-ivory-100">
              <tr>
                <th className={`${th} text-left`}>{T.t("yogas.colPlanet")}</th>
                {Array.from({ length: 12 }, (_, h) => (
                  <th key={h} className={th}>
                    <div>{h + 1}</div>
                    <div className="font-normal normal-case text-indigo-ink/45">{signAbbr(houseSign(h))}</div>
                    <div className="min-h-3 whitespace-normal font-normal normal-case leading-tight text-gold">{(occupants[houseSign(h)] ?? []).join(" ")}</div>
                  </th>
                ))}
                <th className={th}>{T.t("yogas.colTotal")}</th>
              </tr>
            </thead>
            <tbody>
              {SEVEN.map((p) => {
                const r = row(p);
                return (
                  <tr key={p} className="border-b border-gold-pale/40">
                    <td className="px-2 py-1.5"><PlanetName p={p} /></td>
                    {r.map((n, h) => (
                      <td key={h} className={`${td} ${bavTone(n, mode)}`}>{n}</td>
                    ))}
                    <td className={`${td} font-semibold text-indigo-night`}>{r.reduce((a, b) => a + b, 0)}</td>
                  </tr>
                );
              })}
              {lr && (
                <tr className="border-b border-gold-pale/40 italic" data-testid="av-lagna-row">
                  <td className="px-2 py-1.5"><PlanetName p="Lagna" /></td>
                  {lr.map((n, h) => (
                    <td key={h} className={`${td} ${bavTone(n, mode)}`}>{n}</td>
                  ))}
                  <td className={`${td} font-semibold text-indigo-night`}>{lr.reduce((a, b) => a + b, 0)}</td>
                </tr>
              )}
              {savRow && (
                <tr className="border-t-2 border-gold-pale bg-ivory-50" data-testid="av-sav-row">
                  <td className="px-2 py-2 font-semibold text-indigo-night">{T.t("yogas.sav")}</td>
                  {savRow.byHouse.map((n, h) => (
                    <td key={h} className={`${td} ${mode === "raw" ? savTone(n) : ""}`}>{n}</td>
                  ))}
                  <td className={`${td} font-bold text-indigo-night`}>{savRow.total}</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        <p className="mt-2 text-[11px] text-indigo-ink/55">
          {mode === "raw"
            ? T.t("yogas.avLegendRaw")
            : mode === "trikona"
              ? T.t("yogas.avLegendTrikona")
              : T.t("yogas.avLegendEkadhipatya")}
          {mode !== "raw" && savRow && <> {T.t("yogas.avLegendSavReduced")}</>}
          {lr && <> {T.t("yogas.avLagnaNote")}</>}
        </p>
      </div>

      {av.analysis && <Reading a={av.analysis} />}

      <div className="card p-5">
        <h3 className="mb-1 font-serif text-lg text-indigo-night">{T.t("yogas.shodhyaTitle")}</h3>
        <p className="mb-3 text-xs text-indigo-ink/55">
          {T.t("yogas.shodhyaIntro")}
        </p>
        <div className="overflow-x-auto rounded-lg border border-gold-pale/70">
          <table className="w-full border-collapse text-xs">
            <thead className="bg-ivory-100">
              <tr>
                <th className={`${th} text-left`}>{T.t("yogas.colPlanet")}</th>
                <th className={th}>{T.t("yogas.colBavTotal")}</th>
                <th className={th}>{T.t("yogas.colBindusPlaced")}</th>
                <th className={th}>{T.t("yogas.colRasiPinda")}</th>
                <th className={th}>{T.t("yogas.colGrahaPinda")}</th>
                <th className={th}>{T.t("yogas.colShodhyaPinda")}</th>
              </tr>
            </thead>
            <tbody>
              {SEVEN.map((p) => {
                const b = av.bav[p];
                return (
                  <tr key={p} className="border-b border-gold-pale/40 last:border-0 even:bg-ivory-50/60">
                    <td className="px-2 py-1.5"><PlanetName p={p} /></td>
                    <td className={td}>{b.total}</td>
                    <td className={td}>{b.bindus_in_own_sign}</td>
                    <td className={td}>{b.rasi_pinda}</td>
                    <td className={td}>{b.graha_pinda}</td>
                    <td className={`${td} font-semibold text-indigo-night`}>{b.shodhya_pinda}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card p-5 print:hidden">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="font-serif text-lg text-indigo-night">{T.t("yogas.prastaraTitle")}</h3>
            <p className="text-xs text-indigo-ink/55">{T.t("yogas.prastaraIntro")}</p>
          </div>
          <select
            value={prastara}
            onChange={(e) => setPrastara(e.target.value)}
            className="rounded-lg border border-gold-pale bg-white px-2 py-1 text-xs"
          >
            {SEVEN.map((p) => <option key={p} value={p}>{T.t("yogas.prastaraOption", { planet: T.term("planet", p) })}</option>)}
            {av.lagna_bav && <option value="Lagna">{T.t("yogas.prastaraOption", { planet: T.term("term", "Lagna") })}</option>}
          </select>
        </div>
        <div className="overflow-x-auto rounded-lg border border-gold-pale/70">
          <table className="w-full table-fixed border-collapse text-xs">
            <colgroup><col className="w-24" /></colgroup>
            <thead className="bg-ivory-100">
              <tr>
                <th className={`${th} text-left`}>{T.t("yogas.colFrom")}</th>
                {Array.from({ length: 12 }, (_, h) => (
                  <th key={h} className={th}>{h + 1}<div className="font-normal normal-case text-indigo-ink/45">{signAbbr(houseSign(h))}</div></th>
                ))}
              </tr>
            </thead>
            <tbody>
              {CONTRIB.map((c) => (
                <tr key={c} className="border-b border-gold-pale/40">
                  <td className="px-2 py-1"><PlanetName p={c} /></td>
                  {Array.from({ length: 12 }, (_, h) => (
                    <td key={h} className={td}>
                      {pr.prastara[c][houseSign(h)] ? <span className="text-gold">●</span> : <span className="text-indigo-ink/15">·</span>}
                    </td>
                  ))}
                </tr>
              ))}
              <tr className="bg-ivory-50">
                <td className="px-2 py-1.5 font-semibold text-indigo-night">{T.t("yogas.bindusRow")}</td>
                {Array.from({ length: 12 }, (_, h) => (
                  <td key={h} className={`${td} font-semibold text-indigo-night`}>{pr.by_sign[houseSign(h)]}</td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div className="flex items-start gap-2 rounded-xl border border-gold-pale/70 bg-ivory-50 p-4 text-[11px] leading-relaxed text-indigo-ink/65">
        <Info size={14} className="mt-0.5 shrink-0 text-gold" />
        <span>
          {T.t("yogas.avMethodNote")}
        </span>
      </div>
    </div>
  );
}
