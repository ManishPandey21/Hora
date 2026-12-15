"use client";

import { appPath } from "@/lib/appPath";


import { useState } from "react";
import { Loader2, RefreshCw } from "lucide-react";
import type { Kp, KpRuling, Kundali } from "@/lib/types";
import type { UiKey } from "@/i18n/ui/en";
import AiReading, { fetchReading, type AiState } from "@/components/AiReading";
import { Fact, Switch, Table } from "./SpecializedTab";
import { useT } from "@/i18n";
import { birthWall } from "@/lib/birthZone";

const td = "px-2.5 py-1.5 text-indigo-ink/80 tabular-nums";
const row = "border-b border-gold-pale/40 last:border-0 even:bg-ivory-50/60";
const VERDICT_STYLE = {
  promised: "bg-emerald-50 text-emerald-800 border-emerald-200",
  mixed: "bg-amber-50 text-amber-800 border-amber-200",
  not_promised: "bg-rose-50 text-rose-800 border-rose-200",
} as const;

type Props = {
  k: Kundali;
  ai: AiState;
  setAi: (s: AiState) => void;
  view: boolean;
  setView: (on: boolean) => void;
};

export default function KpTab(props: Props) {
  const T = useT();
  const kp = props.k.kp;
  if (!kp) return <div className="card p-6 text-sm text-indigo-ink/60">{T.t("kp.unavailableOld")}</div>;
  if (!kp.available) {
    return <div className="card p-6 text-sm text-indigo-ink/60" data-testid="kp-unavailable">{T.t("kp.unavailableLatitude")}</div>;
  }
  return <KpView {...props} kp={kp} />;
}

function KpView({ k, kp, ai, setAi, view, setView }: Props & { kp: Extract<Kp, { available: true }> }) {
  const T = useT();
  const P = (x: string) => T.term("planet", x);
  const S = (x: string) => T.term("sign", x);
  const hs = (xs: number[]) => (xs.length ? xs.join(", ") : "—");
  const deg = (d: number) => `${d.toFixed(2)}°`;
  // The Ruling Planets shown, starred and sent to the AI: the chart's own until refreshed.
  const [rp, setRp] = useState<KpRuling>(kp.ruling_planets);

  async function runAi() {
    setView(true);
    if (ai.status === "done" || ai.status === "loading") return;
    setAi({ status: "loading" });
    setAi(await fetchReading("/api/predictions/kp", { kundali: { ...k, kp: { ...kp, ruling_planets: rp } } }));
  }

  function refreshed(next: KpRuling) {
    setRp(next);
    if (ai.status === "done") setAi({ status: "idle" });   // the next reading uses the new Ruling Planets
  }

  return (
    <div className="space-y-6" data-testid="kp">
      <div className="card space-y-4 p-5">
        <div className="flex flex-wrap items-start gap-3">
          <div className="min-w-0 flex-1">
            <h3 className="font-serif text-lg text-indigo-night">{T.t("kp.title")}</h3>
            <p className="mt-1 text-xs text-indigo-ink/55">{T.t("kp.intro")}</p>
          </div>
          <Switch ai={view} onAi={runAi} onChart={() => setView(false)} testId="kp-ai" />
        </div>
        {view ? <AiReading state={ai} testId="kp-reading" /> : <Events kp={kp} ruling={rp.planets} />}
      </div>

      <Ruling k={k} rp={rp} onRefresh={refreshed} />

      <div className="card space-y-3 p-5">
        <h4 className="font-serif text-base text-indigo-night">{T.t("kp.cusps")}</h4>
        <Table testId="kp-cusps" head={[T.t("kp.cusp"), T.t("kp.position"), T.t("kp.signLord"), T.t("kp.starLord"), T.t("kp.subLord")]}>
          {kp.cusps.map((c) => (
            <tr key={c.house} className={row}>
              <td className={`${td} font-semibold`}>{c.house}</td>
              <td className={td}>{S(c.sign)} {deg(c.degree)}</td>
              <td className={td}>{P(c.sign_lord)}</td>
              <td className={td}>{P(c.star_lord)}</td>
              <td className={`${td} font-semibold text-indigo-night`}>{P(c.sub_lord)}</td>
            </tr>
          ))}
        </Table>
      </div>

      <div className="card space-y-3 p-5">
        <h4 className="font-serif text-base text-indigo-night">{T.t("kp.planets")}</h4>
        <p className="text-xs text-indigo-ink/55">{T.t("kp.levelsNote")}</p>
        <Table testId="kp-planets" head={[T.t("kp.planet"), T.t("kp.position"), T.t("kp.bhava"),
          `${T.t("kp.signLord")} → ${T.t("kp.starLord")} → ${T.t("kp.subLord")}`, "A", "B", "C", "D"]}>
          {kp.planets.map((p) => (
            <tr key={p.planet} className={row}>
              <td className={`${td} font-semibold`}>{P(p.planet)}{p.retrograde && !["Rahu", "Ketu"].includes(p.planet) ? " ℞" : ""}</td>
              <td className={td}>{S(p.sign)} {deg(p.degree)}</td>
              <td className={td}>{p.house}</td>
              <td className={td}>{P(p.sign_lord)} → {P(p.star_lord)} → {P(p.sub_lord)}</td>
              {(["A", "B", "C", "D"] as const).map((lv) => <td key={lv} className={td}>{hs(p.signifies[lv])}</td>)}
            </tr>
          ))}
        </Table>
      </div>

      {kp.house_significators && (
        <div className="card space-y-3 p-5">
          <h4 className="font-serif text-base text-indigo-night">{T.t("kp.houseSig")}</h4>
          <p className="text-xs text-indigo-ink/55">{T.t("kp.houseSigNote")}</p>
          <Table testId="kp-house-sig" head={[T.t("kp.house"), "A", "B", "C", "D"]}>
            {kp.house_significators.map((h) => (
              <tr key={h.house} className={row}>
                <td className={`${td} font-semibold`}>{h.house}</td>
                {(["A", "B", "C", "D"] as const).map((lv) => (
                  <td key={lv} className={td}>{h[lv].length ? h[lv].map(P).join(", ") : "—"}</td>
                ))}
              </tr>
            ))}
          </Table>
        </div>
      )}
    </div>
  );
}

function Events({ kp, ruling }: { kp: Extract<Kp, { available: true }>; ruling: string[] }) {
  const T = useT();
  const P = (x: string) => T.term("planet", x);
  const hs = (xs: number[]) => (xs.length ? xs.join(", ") : "—");
  const d = (iso: string) => T.date(iso, { utc: true });
  return (
    <div className="space-y-3">
      <h4 className="font-serif text-base text-indigo-night">{T.t("kp.events")}</h4>
      <p className="text-xs text-indigo-ink/55">{T.t("kp.eventsNote")} {T.t("kp.rulingMark")}</p>
      <p className="rounded-md border border-indigo-ink/10 bg-ivory-50 px-3 py-2 text-xs italic text-indigo-ink/70"
         data-testid="kp-tested-note">{T.t("kp.testedNote")}</p>
      <div className="grid gap-3 md:grid-cols-2" data-testid="kp-events">
        {kp.events.map((e) => (
          <div key={e.id} className="rounded-lg border border-gold-pale/70 bg-ivory-50 p-3" data-testid={`kp-event-${e.id}`}>
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="text-sm font-semibold text-indigo-night">{T.t(`kp.ev.${e.id}` as UiKey)}</div>
                <div className="text-[11px] text-indigo-ink/55">
                  {T.t("kp.cusp")} {e.cusp} · {T.t("kp.houses")} {hs(e.group)} · {T.t("kp.against", { list: hs(e.negating) })}
                </div>
              </div>
              <span className={`shrink-0 rounded-full border px-2 py-0.5 text-[11px] font-semibold ${VERDICT_STYLE[e.verdict]}`}
                    data-testid="kp-verdict">
                {T.t(`kp.v.${e.verdict}` as UiKey)}
              </span>
            </div>
            <div className="mt-2 text-xs text-indigo-ink/75">
              <span className="text-indigo-ink/50">{T.t("kp.chain")}: </span>
              {e.sub_lord_houses
                ? <>{P(e.sub_lord)} ({hs(e.sub_lord_houses)}) → {P(e.sub_lord_star_lord)} ({hs(e.star_lord_houses)})</>
                : <>{P(e.sub_lord)} → {P(e.sub_lord_star_lord)} ({hs(e.star_lord_houses)})</>}
            </div>
            {e.id === "children" && kp.notes?.includes("children_without_marriage") && (
              <p className="mt-2 rounded-md border border-amber-200 bg-amber-50 px-2 py-1.5 text-[11px] text-amber-900"
                 data-testid="kp-note-children">
                ⚠ {T.t("kp.noteChildrenWithoutMarriage")}
              </p>
            )}
            {e.verdict !== "not_promised" && (
              <div className="mt-2 text-xs">
                <div className="text-indigo-ink/50">{T.t("kp.windows")}</div>
                {e.windows.length ? (
                  <ul className="mt-0.5 space-y-0.5 text-indigo-ink/80">
                    {e.windows.map((w) => (
                      <li key={w.start}>
                        {[w.mahadasha, w.antardasha].map((l) => P(l) + (ruling.includes(l) ? "★" : "")).join("–")}: {d(w.start)} – {d(w.end)}
                      </li>
                    ))}
                  </ul>
                ) : <div className="text-indigo-ink/60">{T.t("kp.noWindows")}</div>}
                {e.windows_basis === "any" && e.windows.length > 0 && (
                  <div className="mt-1 text-[11px] italic text-indigo-ink/55">{T.t("kp.weakBasis")}</div>
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

function Ruling({ k, rp, onRefresh }: { k: Kundali; rp: KpRuling; onRefresh: (rp: KpRuling) => void }) {
  const T = useT();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(false);
  const P = (x: string) => T.term("planet", x);
  const chain = (c: KpRuling["asc"]) => `${P(c.sign_lord)} → ${P(c.star_lord)} → ${P(c.sub_lord)}`;
  // Shown in the chart's own time zone, like every other time in the app.
  const local = birthWall(rp.at, k.meta);

  async function refresh() {
    setBusy(true);
    setErr(false);
    try {
      const res = await fetch(appPath("/api/kp/ruling"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ latitude: k.meta.latitude, longitude: k.meta.longitude, ayanamsa: k.meta.ayanamsa, node_type: k.meta.node_type }),
      });
      const data = await res.json();
      if (!res.ok || !data.planets) throw new Error("bad reply");
      onRefresh(data);
    } catch {
      setErr(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card space-y-3 p-5" data-testid="kp-ruling">
      <div className="flex flex-wrap items-center gap-3">
        <div className="min-w-0 flex-1">
          <h4 className="font-serif text-base text-indigo-night">{T.t("kp.ruling")}</h4>
          <p className="text-xs text-indigo-ink/55" data-testid="kp-ruling-at">{T.t("kp.rulingAt", { time: T.date(local, { time: true, utc: true }) })}</p>
        </div>
        <button onClick={refresh} disabled={busy} className="btn-ghost no-print text-xs" data-testid="kp-refresh">
          {busy ? <Loader2 size={13} className="animate-spin" /> : <RefreshCw size={13} />} {T.t("kp.refresh")}
        </button>
      </div>
      {err && <p className="text-xs text-rose-700">{T.t("kp.refreshFail")}</p>}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Fact label={T.t("kp.dayLord")}>{P(rp.day_lord)}</Fact>
        <Fact label={T.t("kp.asc")}>{chain(rp.asc)}</Fact>
        <Fact label={T.t("kp.moon")}>{chain(rp.moon)}</Fact>
        <Fact label={T.t("kp.nodes")}>{rp.nodes.length ? rp.nodes.map(P).join(", ") : "—"}</Fact>
      </div>
      <p className="text-sm text-indigo-night">
        <span className="font-semibold">{T.t("kp.all")}:</span> <span data-testid="kp-ruling-all">{rp.planets.map(P).join(", ")}</span>
      </p>
    </div>
  );
}
