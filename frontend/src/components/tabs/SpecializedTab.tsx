"use client";

import { BookOpen, Sparkles } from "lucide-react";
import type { BnnLink, Kundali } from "@/lib/types";
import type { UiKey } from "@/i18n/ui/en";
import AiReading, { fetchReading, type AiState } from "@/components/AiReading";
import SudarshanaWheel from "@/components/SudarshanaWheel";
import { useT } from "@/i18n";

const th = "border-b border-gold-pale/70 px-2.5 py-2 text-left text-[10px] font-semibold uppercase tracking-wide text-indigo-ink/55";
const td = "px-2.5 py-1.5 text-indigo-ink/80 tabular-nums";
const row = "border-b border-gold-pale/40 last:border-0 even:bg-ivory-50/60";

export function Table({ head, children, testId }: { head: string[]; children: React.ReactNode; testId?: string }) {
  return (
    <div className="overflow-x-auto rounded-lg border border-gold-pale/70" data-testid={testId}>
      <table className="w-full border-collapse text-xs">
        <thead className="bg-ivory-100">
          <tr>{head.map((h, i) => <th key={i} className={th}>{h}</th>)}</tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

export function Fact({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="rounded-lg border border-gold-pale/70 bg-ivory-50 p-3">
      <div className="text-[10px] font-semibold uppercase tracking-wide text-indigo-ink/50">{label}</div>
      <div className="mt-1 text-sm text-indigo-night">{children}</div>
    </div>
  );
}

export type SpecializedAi = { bcp: AiState; sudarshana: AiState; bnn: AiState };
export type SpecializedView = { bcp: boolean; sudarshana: boolean; bnn: boolean };

type Props = {
  k: Kundali;
  ai: SpecializedAi;
  setAi: (m: keyof SpecializedAi, s: AiState) => void;
  view: SpecializedView;
  setView: (m: keyof SpecializedAi, on: boolean) => void;
};

/** Run (or reuse) one system's AI reading and switch that system to its reading view. */
function useRunAi({ k, ai, setAi, setView }: Props) {
  return async (m: keyof SpecializedAi) => {
    setView(m, true);
    if (ai[m].status === "done" || ai[m].status === "loading") return;
    setAi(m, { status: "loading" });
    setAi(m, await fetchReading(`/api/predictions/${m}`, { kundali: k }));
  };
}

export default function SpecializedTab(props: Props) {
  const T = useT();
  return (
    <div className="space-y-6">
      {props.k.specialized
        ? <BcpSudarshana {...props} />
        : <div className="card p-6 text-sm text-indigo-ink/60">{T.t("sp.unavailable")}</div>}
      {props.k.bnn
        ? <BnnSection {...props} />
        : props.k.specialized && <div className="card p-6 text-sm text-indigo-ink/60">{T.t("sp.unavailable")}</div>}
    </div>
  );
}

/** Toggle between the computed factors and the AI reading for one system. */
export function Switch({ ai, onAi, onChart, testId }: { ai: boolean; onAi: () => void; onChart: () => void; testId: string }) {
  const T = useT();
  const tab = (on: boolean) =>
    `inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition ${
      on ? "bg-indigo-ink text-ivory-50" : "text-indigo-ink/70"
    }`;
  return (
    <div className="no-print inline-flex rounded-lg border border-gold-pale bg-white p-0.5">
      <button onClick={onChart} className={tab(!ai)}><BookOpen size={13} /> {T.t("sp.chartButton")}</button>
      <button onClick={onAi} className={tab(ai)} data-testid={testId}><Sparkles size={13} /> {T.t("sp.aiButton")}</button>
    </div>
  );
}

function BcpSudarshana(props: Props) {
  const { k, ai, view, setView } = props;
  const T = useT();
  const sp = k.specialized!;
  const b = sp.bcp;
  const s = sp.sudarshana;
  const d = (iso: string) => T.date(iso, { utc: true });
  const ringName = (r: string) => (r === "Lagna" ? T.termLabel("term", "Lagna") : T.termLabel("planet", r));
  const plist = (xs: string[]) => (xs.length ? xs.map((x) => T.term("planet", x)).join(", ") : T.t("sp.none"));

  const runAi = useRunAi(props);

  return (
    <div className="space-y-6">
      {/* BCP */}
      <div className="card space-y-4 p-5" data-testid="sp-bcp">
        <div className="flex flex-wrap items-start gap-3">
          <div className="min-w-0 flex-1">
            <h3 className="font-serif text-lg text-indigo-night">{T.t("sp.bcp.title")}</h3>
            <p className="mt-1 text-xs text-indigo-ink/55">{T.t("sp.bcp.intro")}</p>
          </div>
          <Switch ai={view.bcp} onAi={() => runAi("bcp")} onChart={() => setView("bcp", false)} testId="sp-bcp-ai" />
        </div>
        <p className="text-sm font-medium text-indigo-night">
          {T.t("sp.running", { n: b.running_year, start: d(b.year_start), end: d(b.year_end) })}
        </p>
        {view.bcp ? (
          <AiReading state={ai.bcp} testId="sp-bcp-reading" />
        ) : (
          <>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Fact label={T.t("sp.bcp.active")}>
                <span className="font-semibold" data-testid="sp-bcp-house">{T.ordinal(b.house)} · {T.term("sign", b.sign)}</span>
              </Fact>
              <Fact label={T.t("sp.occupants")}>{plist(b.occupants)}</Fact>
              <Fact label={T.t("sp.lord")}>
                {b.lord_house_lordships.length
                  ? T.t("sp.bcp.lordLine", {
                      lord: T.term("planet", b.lord), house: T.ordinal(b.lord_house), sign: T.term("sign", b.lord_sign),
                      owns: b.lord_house_lordships.map((h) => T.ordinal(h)).join(", "),
                    })
                  : T.t("sp.bcp.lordOnly", { lord: T.term("planet", b.lord), house: T.ordinal(b.lord_house), sign: T.term("sign", b.lord_sign) })}
              </Fact>
              <Fact label={T.t("sp.bcp.aspectedBy")}>
                {plist(b.aspected_by)}
                {b.sav != null && (
                  <div className="text-xs text-indigo-ink/55">{T.t("sp.bcp.sav")}: {b.sav}</div>
                )}
              </Fact>
            </div>
            <h4 className="text-xs font-semibold uppercase tracking-wide text-indigo-ink/55">{T.t("sp.bcp.upcoming")}</h4>
            <Table head={[T.t("sp.year"), T.t("sp.house"), T.t("sp.sign"), T.t("sp.from"), T.t("sp.to")]} testId="sp-bcp-years">
              {b.upcoming.map((u) => {
                const cur = u.running_year === b.running_year;
                return (
                  <tr key={u.running_year} className={`${row} ${cur ? "font-semibold text-indigo-night" : ""}`}>
                    <td className={td}>{u.running_year}{cur ? " ★" : ""}</td>
                    <td className={td}>{T.ordinal(u.house)}</td>
                    <td className={td}>{T.term("sign", u.sign)}</td>
                    <td className={td}>{d(u.start)}</td>
                    <td className={td}>{d(u.end)}</td>
                  </tr>
                );
              })}
            </Table>
          </>
        )}
      </div>

      {/* Sudarshana Chakra */}
      <div className="card space-y-4 p-5" data-testid="sp-sud">
        <div className="flex flex-wrap items-start gap-3">
          <div className="min-w-0 flex-1">
            <h3 className="font-serif text-lg text-indigo-night">{T.t("sp.sud.title")}</h3>
            <p className="mt-1 text-xs text-indigo-ink/55">{T.t("sp.sud.intro")}</p>
          </div>
          <Switch ai={view.sudarshana} onAi={() => runAi("sudarshana")} onChart={() => setView("sudarshana", false)} testId="sp-sud-ai" />
        </div>
        <p className="text-sm font-medium text-indigo-night">
          {T.t("sp.running", { n: s.running_year, start: d(s.year_start), end: d(s.year_end) })}
        </p>
        {view.sudarshana ? (
          <AiReading state={ai.sudarshana} testId="sp-sud-reading" />
        ) : (
          <>
            <div className="grid items-center gap-5 md:grid-cols-[340px_1fr]">
              <div>
                <SudarshanaWheel rings={s.rings} />
                <p className="mt-1 text-center text-[11px] text-indigo-ink/50">{T.t("sp.sud.legend")}</p>
              </div>
              <div className="space-y-3">
                <Table head={[T.t("sp.sud.ring"), T.t("sp.sud.base"), T.t("sp.sud.yearSign"), T.t("sp.lord"), T.t("sp.sud.fromLagna"), T.t("sp.occupants")]} testId="sp-sud-rings">
                  {s.rings.map((r) => (
                    <tr key={r.ring} className={row}>
                      <td className={td}>{ringName(r.ring)}</td>
                      <td className={td}>{T.term("sign", r.base_sign)}</td>
                      <td className={`${td} font-semibold`}>{T.term("sign", r.sign)}</td>
                      <td className={td}>{T.term("planet", r.lord)}</td>
                      <td className={td}>{T.ordinal(r.house_from_lagna)}</td>
                      <td className={td}>{plist(r.occupants)}</td>
                    </tr>
                  ))}
                </Table>
                <div className="rounded-lg border border-gold/40 bg-gold/5 p-3 text-sm text-indigo-night" data-testid="sp-sud-confluence">
                  <span className="font-semibold">{T.t("sp.sud.confluence")}: </span>
                  {s.confluence.length
                    ? s.confluence.map((c) => T.t("sp.sud.confluenceLine", {
                        sign: T.term("sign", c.sign),
                        rings: c.rings.map((x) => (x === "Lagna" ? T.term("term", "Lagna") : T.term("planet", x))).join(", "),
                      })).join("; ")
                    : T.t("sp.sud.noConfluence")}
                </div>
              </div>
            </div>
            <h4 className="text-xs font-semibold uppercase tracking-wide text-indigo-ink/55">{T.t("sp.sud.months")}</h4>
            <Table head={[T.t("sp.sud.month"), T.t("sp.from"), T.t("sp.to"), ...s.rings.map((r) => ringName(r.ring))]} testId="sp-sud-months">
              {s.months.map((m) => (
                <tr key={m.month} className={`${row} ${m.current ? "font-semibold text-indigo-night" : ""}`}>
                  <td className={td}>{m.month}{m.current ? " ★" : ""}</td>
                  <td className={td}>{d(m.start)}</td>
                  <td className={td}>{d(m.end)}</td>
                  {s.rings.map((r) => <td key={r.ring} className={td}>{T.term("sign", m.signs[r.ring])}</td>)}
                </tr>
              ))}
            </Table>
          </>
        )}
      </div>
    </div>
  );
}

const RETRO_MARK = "℞";

/** Bhrigu Nandi Nadi: directional trines, karaka links, sign exchanges and transits. */
function BnnSection(props: Props) {
  const { k, ai, view, setView } = props;
  const T = useT();
  const b = k.bnn!;
  const runAi = useRunAi(props);
  const P = (x: string) => T.term("planet", x);
  const rel = (r: string) => T.t(`sp.bnn.rel.${r}` as UiKey);
  const link = (l: BnnLink) =>
    `${P(l.planet)} (${[rel(l.relation), l.position && rel(l.position), l.via_retrograde && rel("via_retrograde")].filter(Boolean).join(", ")})`;
  const acts = (a: { planet: string; relation: string }[]) =>
    a.length ? a.map((x) => `${P(x.planet)} (${rel(x.relation)})`).join(", ") : T.t("sp.none");

  return (
    <div className="card space-y-4 p-5" data-testid="sp-bnn">
      <div className="flex flex-wrap items-start gap-3">
        <div className="min-w-0 flex-1">
          <h3 className="font-serif text-lg text-indigo-night">{T.t("sp.bnn.title")}</h3>
          <p className="mt-1 text-xs text-indigo-ink/55">{T.t("sp.bnn.intro")}</p>
        </div>
        <Switch ai={view.bnn} onAi={() => runAi("bnn")} onChart={() => setView("bnn", false)} testId="sp-bnn-ai" />
      </div>
      {view.bnn ? (
        <AiReading state={ai.bnn} testId="sp-bnn-reading" />
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4" data-testid="sp-bnn-directions">
            {b.directions.map((d) => (
              <Fact key={d.direction} label={`${T.t(`sp.bnn.dir.${d.direction}` as UiKey)} · ${d.signs.map((x) => T.term("sign", x)).join(", ")}`}>
                {d.planets.length
                  ? d.planets.map((p) => `${P(p.planet)} ${p.degree.toFixed(1)}°`).join(", ")
                  : <span className="text-indigo-ink/50">{T.t("sp.none")}</span>}
              </Fact>
            ))}
          </div>
          <h4 className="text-xs font-semibold uppercase tracking-wide text-indigo-ink/55">{T.t("sp.bnn.karakas")}</h4>
          <Table head={[T.t("sp.bnn.karaka"), T.t("sp.bnn.placement"), T.t("sp.bnn.links")]} testId="sp-bnn-karakas">
            {b.karakas.map((c) => (
              <tr key={c.planet} className={row}>
                <td className={`${td} align-top`}>
                  <div className="font-medium text-indigo-night">{T.termLabel("planet", c.planet)}</div>
                  <div className="text-[11px] text-indigo-ink/55">{T.t(`sp.bnn.kar.${c.planet}` as UiKey)}</div>
                </td>
                <td className={`${td} align-top`}>{T.term("sign", c.sign)} {c.degree.toFixed(1)}°{c.retrograde ? ` ${RETRO_MARK}` : ""}</td>
                <td className={`${td} align-top whitespace-normal`}>{c.links.length ? c.links.map(link).join("; ") : T.t("sp.none")}</td>
              </tr>
            ))}
          </Table>
          <p className="text-sm text-indigo-night" data-testid="sp-bnn-exchanges">
            <span className="font-semibold">{T.t("sp.bnn.exchanges")}: </span>
            {b.exchanges.length
              ? b.exchanges.map((x) => T.t("sp.bnn.exchangeLine", { a: P(x.planets[0]), sa: T.term("sign", x.signs[0]), b: P(x.planets[1]), sb: T.term("sign", x.signs[1]) })).join("; ")
              : T.t("sp.none")}
          </p>
          {(b.transits.current.length > 0 || b.transits.upcoming.length > 0) && (
          <h4 className="text-xs font-semibold uppercase tracking-wide text-indigo-ink/55">{T.t("sp.bnn.transits")}</h4>
          )}
          <div className="grid gap-3 sm:grid-cols-2">
            {b.transits.current.map((c) => (
              <Fact key={c.planet} label={T.t("sp.bnn.nowLine", { planet: P(c.planet), sign: T.term("sign", c.sign) }) + (c.retrograde ? ` ${RETRO_MARK}` : "")}>
                {acts(c.activates)}
              </Fact>
            ))}
          </div>
          {b.transits.upcoming.length > 0 && (
            <Table head={[T.t("sp.bnn.date"), T.t("sp.bnn.planet"), T.t("sp.sign"), T.t("sp.bnn.activates")]} testId="sp-bnn-upcoming">
              {b.transits.upcoming.map((u) => (
                <tr key={`${u.planet}-${u.date}`} className={row}>
                  <td className={td}>{T.date(u.date, { utc: true })}</td>
                  <td className={td}>{P(u.planet)}{u.retrograde ? ` ${RETRO_MARK}` : ""}</td>
                  <td className={td}>{T.term("sign", u.sign)}</td>
                  <td className={`${td} whitespace-normal`}>{acts(u.activates)}</td>
                </tr>
              ))}
            </Table>
          )}
        </>
      )}
    </div>
  );
}
