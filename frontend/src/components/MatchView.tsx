"use client";

import { appPath } from "@/lib/appPath";


import { useEffect, useRef, useState } from "react";
import { Heart, Loader2, Pencil, FileDown, AlertCircle, CheckCircle2, MinusCircle, XCircle } from "lucide-react";
import BirthForm from "@/components/BirthForm";
import type { BirthInput, MatchResult, MatchPerson, MatchPorutham } from "@/lib/types";
import { useT, type Lang } from "@/i18n";

const BAND_STYLE: Record<string, string> = {
  excellent: "bg-emerald-50 text-emerald-700 border-emerald-200",
  good: "bg-emerald-50 text-emerald-700 border-emerald-200",
  average: "bg-amber-50 text-amber-700 border-amber-200",
  low: "bg-rose-50 text-rose-700 border-rose-200",
};

export default function MatchView({ onBusy }: { onBusy?: (busy: boolean) => void }) {
  const T = useT();
  const [bride, setBride] = useState<BirthInput | null>(null);
  const [groom, setGroom] = useState<BirthInput | null>(null);
  const [result, setResult] = useState<MatchResult | null>(null);
  const [showForms, setShowForms] = useState(true);
  const [loading, setLoading] = useState(false);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [error, setError] = useState("");
  const lastPair = useRef<{ bride: BirthInput; groom: BirthInput } | null>(null);
  const requestId = useRef(0); // only the newest request may update the screen

  useEffect(() => onBusy?.(loading || pdfLoading), [loading, pdfLoading, onBusy]);

  // A language refresh only redraws the shown result: it keeps the old one on
  // failure and leaves the forms as they are (open, with any edits).
  async function runMatch(pair: { bride: BirthInput; groom: BirthInput }, lang: Lang, langRefresh: boolean) {
    const id = ++requestId.current;
    setLoading(true);
    setError("");
    try {
      const res = await fetch(appPath("/api/match"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ bride: { ...pair.bride, lang }, groom: { ...pair.groom, lang }, lang }),
      });
      const data = await res.json().catch(() => ({}));
      if (id !== requestId.current) return;
      if (!res.ok) {
        setError(typeof data.detail === "string" ? data.detail : data.error || T.t("common.calcFailed"));
        if (!langRefresh) setResult(null);
        return;
      }
      lastPair.current = pair;
      setResult(data as MatchResult);
      if (!langRefresh) setShowForms(false);
    } catch (e) {
      if (id !== requestId.current) return;
      setError(String(e));
      if (!langRefresh) setResult(null);
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }

  function check() {
    if (!bride || !groom) return setError(T.t("match.incomplete"));
    runMatch({ bride, groom }, T.lang, false);
  }

  // A new language recomputes the shown result; a failure keeps the old one.
  useEffect(() => {
    if (result && lastPair.current && result.meta.lang !== T.lang) runMatch(lastPair.current, T.lang, true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [T.lang]);

  async function downloadPdf() {
    if (!result) return;
    setPdfLoading(true);
    try {
      const res = await fetch(appPath("/api/export-match-pdf"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ match: result }),
      });
      if (!res.ok) {
        const d = await res.json().catch(() => ({}));
        alert(T.t("common.pdfFailed", { error: d.detail || d.error || res.statusText }));
        return;
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const nm = (s: string) => s.trim().replace(/\s+/g, "_");
      a.download = `${nm(result.bride.name) || "bride"}_${nm(result.groom.name) || "groom"}_matching.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (e) {
      alert(T.t("common.pdfError", { error: String(e) }));
    } finally {
      setPdfLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      {/* The forms stay mounted while hidden, so "Edit details" brings the entries back. */}
      <div className={showForms ? "space-y-6" : "hidden"}>
          <p className="mx-auto max-w-3xl text-center text-sm text-indigo-ink/70">{T.t("match.intro")}</p>
          <div className="grid gap-6 lg:grid-cols-2">
            <BirthForm title={T.t("match.bride")} onChange={setBride} loading={loading} />
            <BirthForm title={T.t("match.groom")} onChange={setGroom} loading={loading} />
          </div>
          <div className="mx-auto max-w-md">
            <button type="button" onClick={check} className="btn-primary w-full" disabled={loading}>
              {loading ? (
                <>
                  <Loader2 size={16} className="animate-spin" /> {T.t("match.checking")}
                </>
              ) : (
                <>
                  <Heart size={16} /> {T.t("match.check")}
                </>
              )}
            </button>
          </div>
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-saffron/30 bg-saffron/10 px-4 py-3 text-sm text-saffron">
          <AlertCircle size={16} className="mt-0.5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {result && <MatchReport r={result} />}

      {result && (
        <div className="flex flex-wrap justify-center gap-3 no-print">
          {!showForms && (
            <button type="button" onClick={() => setShowForms(true)} className="btn-ghost">
              <Pencil size={14} /> {T.t("match.editDetails")}
            </button>
          )}
          <button type="button" onClick={downloadPdf} className="btn-primary" disabled={pdfLoading || loading}>
            {pdfLoading ? <Loader2 size={16} className="animate-spin" /> : <FileDown size={16} />} {T.t("match.pdf")}
          </button>
        </div>
      )}
    </div>
  );
}

function PersonCard({ title, p }: { title: string; p: MatchPerson }) {
  const T = useT();
  const row = (k: string, v: string) => (
    <div className="flex justify-between gap-3 py-0.5">
      <span className="text-indigo-ink/55">{k}</span>
      <span className="text-right text-indigo-night">{v}</span>
    </div>
  );
  return (
    <div className="card p-5 text-sm">
      <p className="text-[11px] uppercase tracking-wide text-gold">{title}</p>
      <p className="mb-2 font-serif text-lg text-indigo-night">{p.name || "—"}</p>
      {row(T.t("match.birth"), p.birth_local)}
      {p.place && row(T.t("form.placeOfBirth"), p.place)}
      {row(T.t("match.moonSign"), p.moon_sign)}
      {row(T.t("match.nakshatra"), `${p.nakshatra} · ${p.pada}`)}
      {row(T.t("match.lagna"), p.lagna)}
    </div>
  );
}

function ResultIcon({ r }: { r: MatchPorutham["result"] }) {
  if (r === "match") return <CheckCircle2 size={16} className="text-emerald-600" />;
  if (r === "partial") return <MinusCircle size={16} className="text-amber-600" />;
  return <XCircle size={16} className="text-rose-600" />;
}

function MatchReport({ r }: { r: MatchResult }) {
  const T = useT();
  const a = r.ashtakoota;
  const p = r.porutham;
  const fmt = (n: number) => (Number.isInteger(n) ? String(n) : n.toFixed(1));
  return (
    <div className="space-y-6">
      <div className="grid gap-4 md:grid-cols-3">
        <PersonCard title={T.t("match.bride")} p={r.bride} />
        <div className="card flex flex-col items-center justify-center p-5 text-center">
          <p className="text-[11px] uppercase tracking-wide text-gold">{T.t("match.score")}</p>
          <p className="font-serif text-5xl text-indigo-night" data-testid="match-total">
            {fmt(a.total)}
            <span className="text-2xl text-indigo-ink/40"> / {a.max}</span>
          </p>
          <span className={`mt-2 rounded-full border px-3 py-0.5 text-xs ${BAND_STYLE[a.band]}`}>{a.band_label}</span>
          <p className="mt-3 text-xs text-indigo-ink/70">{a.verdict}</p>
          <p className="mt-3 text-sm text-indigo-night">
            {T.t("match.porutham")}: {T.t("match.poruthamScore", { n: p.matched, total: p.total })}
          </p>
        </div>
        <PersonCard title={T.t("match.groom")} p={r.groom} />
      </div>

      <section className="card overflow-x-auto p-5">
        <h3 className="mb-3 font-serif text-lg text-indigo-night">{T.t("match.ashtakoota")}</h3>
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-gold-pale text-left text-[11px] uppercase tracking-wide text-indigo-ink/55">
              <th className="py-2 pr-3">{T.t("match.koota")}</th>
              <th className="py-2 pr-3">{T.t("match.bride")}</th>
              <th className="py-2 pr-3">{T.t("match.groom")}</th>
              <th className="py-2 pr-3 text-right">{T.t("match.points")}</th>
              <th className="py-2">{T.t("match.meaning")}</th>
            </tr>
          </thead>
          <tbody>
            {a.kootas.map((k) => (
              <tr key={k.id} className="border-b border-gold-pale/50 align-top">
                <td className="py-2 pr-3 font-medium text-indigo-night">{k.name}</td>
                <td className="py-2 pr-3">{k.bride}</td>
                <td className="py-2 pr-3">{k.groom}</td>
                <td className="whitespace-nowrap py-2 pr-3 text-right">
                  {fmt(k.points)} / {k.max}
                </td>
                <td className="py-2 text-indigo-ink/75">{k.meaning}</td>
              </tr>
            ))}
            <tr className="font-medium">
              <td className="py-2" colSpan={3}>{T.t("match.total")}</td>
              <td className="py-2 pr-3 text-right">{fmt(a.total)} / {a.max}</td>
              <td />
            </tr>
          </tbody>
        </table>
      </section>

      <section className="card p-5">
        <h3 className="mb-3 font-serif text-lg text-indigo-night">{T.t("match.doshas")}</h3>
        <ul className="space-y-2 text-sm">
          {a.doshas.map((d) => (
            <li key={d.id} className="flex flex-wrap items-start gap-2">
              <span className="font-medium text-indigo-night">{d.name}</span>
              <span
                className={`rounded-full border px-2 text-[11px] ${
                  !d.present ? BAND_STYLE.good : d.cancelled ? BAND_STYLE.average : BAND_STYLE.low
                }`}
              >
                {!d.present ? T.t("match.absent") : d.cancelled ? T.t("match.cancelledLabel") : T.t("match.present")}
              </span>
              <span className="w-full text-indigo-ink/75">{d.detail}</span>
            </li>
          ))}
        </ul>
      </section>

      <section className="card overflow-x-auto p-5">
        <h3 className="mb-1 font-serif text-lg text-indigo-night">{T.t("match.porutham")}</h3>
        <p className="mb-3 text-sm text-indigo-ink/70">
          {T.t("match.poruthamScore", { n: p.matched, total: p.total })} · {p.verdict}
        </p>
        <table className="w-full text-sm">
          <tbody>
            {p.items.map((it) => (
              <tr key={it.id} className="border-b border-gold-pale/50 align-top">
                <td className="py-2 pr-3 font-medium text-indigo-night">
                  {it.name}
                  {it.essential && (
                    <span className="ml-2 rounded-full border border-gold-pale px-1.5 text-[10px] text-gold">
                      {T.t("match.essential")}
                    </span>
                  )}
                </td>
                <td className="whitespace-nowrap py-2 pr-3">
                  <span className="inline-flex items-center gap-1">
                    <ResultIcon r={it.result} /> {it.result_label}
                  </span>
                </td>
                <td className="py-2 text-indigo-ink/75">{it.detail}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card p-5 text-sm">
        <h3 className="mb-3 font-serif text-lg text-indigo-night">{T.t("match.additional")}</h3>
        <h4 className="mb-1 font-medium text-indigo-night">{T.t("match.mangal")}</h4>
        <ul className="mb-2 list-disc space-y-1 pl-5 text-indigo-ink/75">
          <li>
            <b>{T.t("match.bride")}:</b> {r.mangal.bride.basis}
          </li>
          <li>
            <b>{T.t("match.groom")}:</b> {r.mangal.groom.basis}
          </li>
        </ul>
        <p className="mb-4 text-indigo-night">{r.mangal.verdict}</p>
        <h4 className="mb-1 font-medium text-indigo-night">{T.t("match.seventh")}</h4>
        <div className="grid gap-3 md:grid-cols-2">
          {r.seventh.map((s) => (
            <div key={s.who}>
              <p className="font-medium text-indigo-ink">{T.t(s.who === "bride" ? "match.bride" : "match.groom")}</p>
              <ul className="list-disc space-y-1 pl-5 text-indigo-ink/75">
                {s.lines.map((l, i) => (
                  <li key={i}>{l}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
        <p className="mt-4 text-[11px] text-indigo-ink/50">{r.meta.rules_note}</p>
      </section>
    </div>
  );
}
