"use client";

import { appPath } from "@/lib/appPath";


import { useEffect, useState } from "react";
import {
  Beaker, ShieldCheck, Sparkles, Gauge, Loader2, CheckCircle2, XCircle,
  AlertTriangle, ChevronDown, ChevronRight, ArrowLeft, Lock, Info,
} from "lucide-react";
import Link from "next/link";

/* ------------------------------- types ---------------------------------- */
type Check = { name: string; kind: string; ok: boolean; detail: string; delta?: number };
type AuditSubject = { blind_id: string; name: string; lagna: string; passed: number; failed: number; checks: Check[] };
type AuditResult = { tolerance_deg: number; baseline_present: boolean; total_passed: number; total_failed: number; subjects: AuditSubject[] };

type DatasetSubject = { blind_id: string; name: string; domain: string; domain_tags: string[]; milestones: number; rodden: string; has_locked_run: boolean };
type DatasetResp = { engine: Record<string, string>; subjects: DatasetSubject[] };

type RunResp = { provider?: string; locked?: { blind_id: string; archetype: string; events: number }[]; error?: string; detail?: string };

type Scores = { domain: number; timing: number; grounding: number; overall: number };
type TimingRow = { milestone: string; type: string; age: number; matched: boolean; by?: { window: string } };
type Halluc = { claim: string; actual: string };
type EvalSubject = {
  blind_id: string; name: string; actual_domain: string; scores: Scores;
  domain: { predicted_archetype: string; matched_tags: string[] };
  timing: { rows: TimingRow[]; matched: number; total: number };
  grounding: { correct: number; verifiable_claims: number; hallucinations: Halluc[]; note: string };
  prediction: { predicted_events: { age_start: number; age_end: number; event: string; category: string; bphs_rule: string }[] };
};
type EvalResult = { evaluated: number; missing_locked_runs: string[]; averages: Scores; subjects: EvalSubject[] };

/* ----------------------------- helpers ----------------------------------- */
const scoreColor = (s: number) =>
  s >= 70 ? "text-emerald-600" : s >= 45 ? "text-gold" : "text-rose-500";
const barColor = (s: number) =>
  s >= 70 ? "bg-emerald-500" : s >= 45 ? "bg-gold" : "bg-rose-400";

function Bar({ label, score }: { label: string; score: number }) {
  return (
    <div className="flex items-center gap-2">
      <span className="w-20 shrink-0 text-xs text-indigo-ink/55">{label}</span>
      <div className="h-2 flex-1 overflow-hidden rounded-full bg-ivory-200">
        <div className={`h-full ${barColor(score)}`} style={{ width: `${score}%` }} />
      </div>
      <span className={`w-8 shrink-0 text-right text-xs font-semibold ${scoreColor(score)}`}>{score}</span>
    </div>
  );
}

function StatTile({ label, value }: { label: string; value: number }) {
  return (
    <div className="card flex flex-col items-center p-4">
      <span className={`font-serif text-3xl ${scoreColor(value)}`}>{value}</span>
      <span className="mt-1 text-[11px] uppercase tracking-wide text-indigo-ink/55">{label}</span>
    </div>
  );
}

async function call<T>(action: string, method: "GET" | "POST", body?: unknown): Promise<T> {
  const res = await fetch(appPath(`/api/benchmark/${action}`), {
    method,
    headers: { "Content-Type": "application/json" },
    ...(method === "POST" ? { body: JSON.stringify(body ?? {}) } : {}),
  });
  const data = await res.json();
  if (!res.ok) throw Object.assign(new Error(data.detail || data.error || res.statusText), { status: res.status });
  return data as T;
}

/* ------------------------------- page ------------------------------------ */
export default function BenchmarkAdmin() {
  const [dataset, setDataset] = useState<DatasetResp | null>(null);
  const [audit, setAudit] = useState<AuditResult | null>(null);
  const [evalRes, setEvalRes] = useState<EvalResult | null>(null);
  const [loading, setLoading] = useState<string>("");
  const [msg, setMsg] = useState<{ kind: "ok" | "warn" | "err"; text: string } | null>(null);
  const [open, setOpen] = useState<Record<string, boolean>>({});

  const refreshDataset = () => call<DatasetResp>("dataset", "GET").then(setDataset).catch(() => {});
  useEffect(() => { refreshDataset(); }, []);

  const run = async (key: string, fn: () => Promise<void>) => {
    setLoading(key); setMsg(null);
    try { await fn(); }
    catch (e) {
      const err = e as Error & { status?: number };
      if (err.status === 503) setMsg({ kind: "warn", text: "Blind run needs an LLM key in the engine env (ANTHROPIC_API_KEY or HORA_ANTHROPIC_API_KEY / OPENAI_API_KEY). Every other step works offline." });
      else setMsg({ kind: "err", text: err.message });
    } finally { setLoading(""); }
  };

  const doAudit = () => run("audit", async () => { setAudit(await call("audit", "GET")); });
  const doBlind = () => run("run", async () => {
    const r = await call<RunResp>("run", "POST", {});
    setMsg({ kind: "ok", text: `Locked ${r.locked?.length ?? 0} blind prediction(s) via ${r.provider}.` });
    await refreshDataset();
  });
  const doEvaluate = () => run("evaluate", async () => { setEvalRes(await call("evaluate", "POST", {})); });

  const toggle = (id: string) => setOpen((o) => ({ ...o, [id]: !o[id] }));
  const lockedCount = dataset?.subjects.filter((s) => s.has_locked_run).length ?? 0;

  return (
    <main className="mx-auto max-w-5xl px-4 py-8 md:px-6 md:py-10">
      <div className="mb-6 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-full border border-gold/40 bg-gradient-to-br from-ivory-100 to-ivory-200">
            <Beaker size={18} className="text-gold" />
          </div>
          <div>
            <h1 className="font-serif text-xl text-indigo-night md:text-2xl">Validation &amp; Benchmarking</h1>
            <p className="text-xs text-indigo-ink/55">Engine audit · zero-cheat blind predictions · ground-truth scorecard</p>
          </div>
        </div>
        <Link href="/" className="btn-ghost"><ArrowLeft size={14} /> Back</Link>
      </div>

      <div className="mb-6 flex items-start gap-2 rounded-2xl border border-gold-pale/70 bg-gradient-to-r from-ivory-100 to-ivory-50 p-4 text-sm text-indigo-ink/75">
        <Info size={16} className="mt-0.5 shrink-0 text-gold" />
        <span>
          Predictions run <strong>blind</strong>: before the AI sees a chart, the name, place and
          every calendar date are stripped and dashas become <em>age ranges</em>, so the model cannot
          recognise a famous birth date. Each prediction is then scored against the person&apos;s real
          milestones. Birth data is Rodden-rated; the engine shares Swiss Ephemeris + Lahiri with
          Jagannatha Hora.
        </span>
      </div>

      {msg && (
        <div className={`mb-5 flex items-start gap-2 rounded-xl border px-4 py-3 text-sm ${
          msg.kind === "ok" ? "border-emerald-200 bg-emerald-50 text-emerald-700"
          : msg.kind === "warn" ? "border-gold/40 bg-gold/10 text-indigo-ink/80"
          : "border-rose-200 bg-rose-50 text-rose-600"}`}>
          {msg.kind === "ok" ? <CheckCircle2 size={16} className="mt-0.5 shrink-0" />
            : <AlertTriangle size={16} className="mt-0.5 shrink-0" />}
          <span>{msg.text}</span>
        </div>
      )}

      {/* Action bar */}
      <div className="mb-6 flex flex-wrap gap-2">
        <button onClick={doAudit} disabled={!!loading} className="btn-ghost">
          {loading === "audit" ? <Loader2 size={15} className="animate-spin" /> : <ShieldCheck size={15} />} Run Math Audit
        </button>
        <button onClick={doBlind} disabled={!!loading} className="btn-ghost">
          {loading === "run" ? <Loader2 size={15} className="animate-spin" /> : <Sparkles size={15} />} Run Blind Predictions
        </button>
        <button onClick={doEvaluate} disabled={!!loading || lockedCount === 0} className="btn-primary"
          title={lockedCount === 0 ? "Run blind predictions first" : "Score the locked predictions"}>
          {loading === "evaluate" ? <Loader2 size={15} className="animate-spin" /> : <Gauge size={15} />} Evaluate Scorecard
        </button>
      </div>

      {/* Dataset */}
      {dataset && (
        <section className="mb-6 card p-5">
          <h2 className="mb-3 font-serif text-lg text-indigo-night">Reference charts ({dataset.subjects.length})</h2>
          <div className="grid gap-2 sm:grid-cols-2">
            {dataset.subjects.map((s) => (
              <div key={s.blind_id} className="flex items-center gap-2 rounded-lg border border-gold-pale/60 bg-white px-3 py-2 text-sm">
                <span className="chip border-gold-pale bg-ivory-100 text-[10px] text-indigo-ink/60">{s.blind_id}</span>
                <span className="font-medium text-indigo-night">{s.name}</span>
                <span className="ml-auto flex items-center gap-1 text-[11px] text-indigo-ink/50">
                  {s.milestones} events · {s.rodden}
                  {s.has_locked_run && <span title="blind prediction locked"><Lock size={11} className="text-gold" /></span>}
                </span>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Audit */}
      {audit && (
        <section className="mb-6 card p-5">
          <h2 className="mb-1 font-serif text-lg text-indigo-night">Engine Math Audit</h2>
          <p className="mb-3 text-xs text-indigo-ink/55">
            Tolerance ±{audit.tolerance_deg}° · baseline {audit.baseline_present ? "present" : "missing"} ·{" "}
            <span className={audit.total_failed ? "text-rose-500" : "text-emerald-600"}>
              {audit.total_passed} passed / {audit.total_failed} failed
            </span>
          </p>
          <div className="space-y-1">
            {audit.subjects.map((s) => (
              <div key={s.blind_id} className="rounded-lg border border-gold-pale/60 bg-white">
                <button onClick={() => toggle(`a-${s.blind_id}`)} className="flex w-full items-center gap-2 px-3 py-2 text-left text-sm">
                  {open[`a-${s.blind_id}`] ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                  {s.failed === 0 ? <CheckCircle2 size={15} className="text-emerald-500" /> : <XCircle size={15} className="text-rose-500" />}
                  <span className="font-medium text-indigo-night">{s.name}</span>
                  <span className="text-xs text-indigo-ink/50">Lagna {s.lagna}</span>
                  <span className="ml-auto text-xs text-indigo-ink/60">{s.passed}/{s.passed + s.failed}</span>
                </button>
                {open[`a-${s.blind_id}`] && (
                  <ul className="border-t border-gold-pale/50 px-4 py-2 text-xs">
                    {s.checks.map((c, i) => (
                      <li key={i} className="flex items-center gap-2 py-0.5">
                        {c.ok ? <CheckCircle2 size={12} className="text-emerald-500" /> : <XCircle size={12} className="text-rose-500" />}
                        <span className="text-indigo-ink/70">{c.name}</span>
                        <span className="chip border-gold-pale bg-ivory-100 text-[9px] text-indigo-ink/50">{c.kind}</span>
                        <span className="text-indigo-ink/45">{c.detail}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Scorecard */}
      {evalRes && (
        <section className="mb-6">
          <h2 className="mb-3 font-serif text-lg text-indigo-night">Blind Prediction Scorecard</h2>
          {evalRes.evaluated === 0 ? (
            <div className="card p-5 text-sm text-indigo-ink/60">
              No locked predictions yet — run the blind step first.
            </div>
          ) : (
            <>
              <div className="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
                <StatTile label="Domain" value={evalRes.averages.domain} />
                <StatTile label="Timing" value={evalRes.averages.timing} />
                <StatTile label="Grounding" value={evalRes.averages.grounding} />
                <StatTile label="Overall" value={evalRes.averages.overall} />
              </div>
              {evalRes.missing_locked_runs.length > 0 && (
                <p className="mb-3 text-xs text-indigo-ink/50">
                  Not yet blind-run: {evalRes.missing_locked_runs.join(", ")}
                </p>
              )}
              <div className="space-y-2">
                {evalRes.subjects.map((r) => (
                  <div key={r.blind_id} className="card p-4">
                    <button onClick={() => toggle(`e-${r.blind_id}`)} className="flex w-full items-center gap-3 text-left">
                      {open[`e-${r.blind_id}`] ? <ChevronDown size={15} /> : <ChevronRight size={15} />}
                      <div className="min-w-0">
                        <div className="truncate font-medium text-indigo-night">
                          <span className="chip mr-1 border-gold-pale bg-ivory-100 text-[10px] text-indigo-ink/60">{r.blind_id}</span>
                          {r.name}
                        </div>
                        <div className="truncate text-xs text-indigo-ink/50">
                          blind archetype: “{r.domain.predicted_archetype}” → {r.actual_domain}
                        </div>
                      </div>
                      <span className={`ml-auto shrink-0 font-serif text-2xl ${scoreColor(r.scores.overall)}`}>{r.scores.overall}</span>
                    </button>
                    <div className="mt-3 grid gap-1.5 sm:max-w-md">
                      <Bar label="Domain" score={r.scores.domain} />
                      <Bar label="Timing" score={r.scores.timing} />
                      <Bar label="Grounding" score={r.scores.grounding} />
                    </div>

                    {open[`e-${r.blind_id}`] && (
                      <div className="mt-4 space-y-4 border-t border-gold-pale/50 pt-3">
                        {/* timing table */}
                        <div>
                          <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-indigo-ink/55">
                            Predicted windows vs. actual milestones (±1 yr)
                          </h4>
                          <div className="overflow-hidden rounded-lg border border-gold-pale/60">
                            <table className="w-full text-xs">
                              <tbody>
                                {r.timing.rows.map((row, i) => (
                                  <tr key={i} className="border-b border-gold-pale/40 last:border-0">
                                    <td className="px-2 py-1 text-indigo-ink/75">{row.milestone}</td>
                                    <td className="px-2 py-1 text-indigo-ink/45">{row.type}</td>
                                    <td className="px-2 py-1 text-right text-indigo-ink/60">age {row.age}</td>
                                    <td className="px-2 py-1 text-right">
                                      {row.matched
                                        ? <span className="text-emerald-600">✓ {row.by?.window}</span>
                                        : <span className="text-rose-400">miss</span>}
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </div>

                        {/* predicted events */}
                        <div>
                          <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-indigo-ink/55">Blind predicted events</h4>
                          <ul className="space-y-1 text-xs text-indigo-ink/75">
                            {r.prediction.predicted_events.map((e, i) => (
                              <li key={i} className="flex gap-2">
                                <span className="shrink-0 font-medium text-indigo-night">Age {e.age_start}–{e.age_end}</span>
                                <span>{e.event} <span className="text-indigo-ink/45">({e.category})</span> — {e.bphs_rule}</span>
                              </li>
                            ))}
                          </ul>
                        </div>

                        {/* grounding */}
                        <div>
                          <h4 className="mb-1 text-xs font-semibold uppercase tracking-wide text-indigo-ink/55">
                            BPHS grounding — {r.grounding.correct}/{r.grounding.verifiable_claims} cited placements verified
                          </h4>
                          {r.grounding.hallucinations.length > 0 ? (
                            <ul className="space-y-1 text-xs">
                              {r.grounding.hallucinations.map((h, i) => (
                                <li key={i} className="flex items-center gap-2 text-rose-600">
                                  <AlertTriangle size={12} /> claimed <em>{h.claim}</em> but chart has <em className="text-indigo-ink/70">{h.actual}</em>
                                </li>
                              ))}
                            </ul>
                          ) : (
                            <p className="text-xs text-emerald-600">No hallucinated placements. {r.grounding.note}</p>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </>
          )}
        </section>
      )}

      <p className="mt-8 text-center text-[11px] text-indigo-ink/40">
        Admin tool · predictions are classical-tradition tendencies, not deterministic forecasts.
      </p>
    </main>
  );
}
