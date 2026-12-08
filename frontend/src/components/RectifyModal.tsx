"use client";

import { useState } from "react";
import {
  X, Plus, Trash2, Clock, Loader2, Sparkles, CheckCircle2, Target, Info,
} from "lucide-react";
import type { BirthInput, RectifyResult, RectifyCandidate } from "@/lib/types";

const EVENT_TYPES = [
  "Marriage", "Job Change", "Promotion", "Birth of Child",
  "Property Purchase", "Relocation", "Custom",
];

interface EventRow {
  type: string;
  date: string;
  note: string;
}

export default function RectifyModal({
  base,
  onClose,
  onApply,
}: {
  base: BirthInput;
  onClose: () => void;
  onApply: (hour: number, minute: number, second: number, label: string) => void;
}) {
  const [windowMin, setWindowMin] = useState(30);
  const [customWindow, setCustomWindow] = useState(false);
  const [step, setStep] = useState(2);
  const [events, setEvents] = useState<EventRow[]>([
    { type: "Marriage", date: "", note: "" },
    { type: "Job Change", date: "", note: "" },
    { type: "Birth of Child", date: "", note: "" },
  ]);
  const [result, setResult] = useState<RectifyResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const setEvent = (i: number, patch: Partial<EventRow>) =>
    setEvents((e) => e.map((row, j) => (j === i ? { ...row, ...patch } : row)));
  const addEvent = () =>
    events.length < 5 && setEvents((e) => [...e, { type: "Promotion", date: "", note: "" }]);
  const removeEvent = (i: number) =>
    events.length > 3 && setEvents((e) => e.filter((_, j) => j !== i));

  async function run() {
    setError("");
    const dated = events.filter((e) => e.date);
    if (dated.length < 3) {
      setError("Please enter at least 3 dated life events.");
      return;
    }
    setLoading(true);
    setResult(null);
    try {
      const res = await fetch("/api/rectify", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...base,
          window_minutes: windowMin,
          step_minutes: step,
          max_candidates: 10,
          events: dated.map((e) => ({ type: e.type, date: e.date, note: e.note })),
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || data.detail || "Rectification failed.");
      } else {
        setResult(data as RectifyResult);
      }
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-indigo-night/40 p-4 backdrop-blur-sm">
      <div className="my-6 w-full max-w-3xl rounded-2xl border border-gold-pale bg-ivory-50 shadow-card">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-gold-pale px-6 py-4">
          <div className="flex items-center gap-2">
            <Target size={18} className="text-gold" />
            <h2 className="font-serif text-lg text-indigo-night">Rectify Birth Time</h2>
          </div>
          <button onClick={onClose} className="rounded-md p-1 text-indigo-ink/50 hover:bg-ivory-100">
            <X size={18} />
          </button>
        </div>

        <div className="max-h-[75vh] overflow-y-auto px-6 py-5">
          <p className="mb-4 text-sm text-indigo-ink/65">
            The engine sweeps the birth time across your uncertainty window and finds the slots
            where the D1/D9/D10/D7 Lagna or the Dasha–Antardasha lords on your event dates shift,
            then scores each candidate against classical BPHS significators.
          </p>

          {/* Window + step */}
          <div className="mb-5 flex flex-wrap items-end gap-4">
            <div>
              <label className="label">Uncertainty window</label>
              <div className="inline-flex rounded-lg border border-gold-pale bg-white p-0.5">
                {[15, 30].map((w) => (
                  <button
                    key={w}
                    onClick={() => { setWindowMin(w); setCustomWindow(false); }}
                    className={`rounded-md px-3 py-1.5 text-sm font-medium transition ${
                      !customWindow && windowMin === w ? "bg-indigo-ink text-ivory-50" : "text-indigo-ink/70"
                    }`}
                  >
                    ±{w} min
                  </button>
                ))}
                <button
                  onClick={() => setCustomWindow(true)}
                  className={`rounded-md px-3 py-1.5 text-sm font-medium transition ${
                    customWindow ? "bg-indigo-ink text-ivory-50" : "text-indigo-ink/70"
                  }`}
                >
                  Custom
                </button>
              </div>
            </div>
            {customWindow && (
              <div>
                <label className="label">± minutes</label>
                <input
                  type="number" min={1} max={240} value={windowMin}
                  onChange={(e) => setWindowMin(Math.max(1, Math.min(240, Number(e.target.value))))}
                  className="input w-24"
                />
              </div>
            )}
            <div>
              <label className="label">Step (min)</label>
              <select className="input w-20" value={step} onChange={(e) => setStep(Number(e.target.value))}>
                <option value={1}>1</option>
                <option value={2}>2</option>
                <option value={5}>5</option>
              </select>
            </div>
            <div className="text-xs text-indigo-ink/50">
              Base time: <span className="font-medium">{pad(base.hour)}:{pad(base.minute)}:{pad(base.second)}</span>
            </div>
          </div>

          {/* Events */}
          <label className="label">Life events (3–5, dated)</label>
          <div className="space-y-2">
            {events.map((ev, i) => (
              <div key={i} className="flex flex-wrap items-center gap-2">
                <select
                  className="input w-44"
                  value={ev.type}
                  onChange={(e) => setEvent(i, { type: e.target.value })}
                >
                  {EVENT_TYPES.map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
                <input
                  type="date"
                  className="input w-44"
                  value={ev.date}
                  onChange={(e) => setEvent(i, { date: e.target.value })}
                />
                {ev.type === "Custom" && (
                  <input
                    className="input flex-1"
                    placeholder="describe event"
                    value={ev.note}
                    onChange={(e) => setEvent(i, { note: e.target.value })}
                  />
                )}
                {events.length > 3 && (
                  <button onClick={() => removeEvent(i)} className="rounded-md p-2 text-indigo-ink/40 hover:bg-ivory-100 hover:text-rose-500">
                    <Trash2 size={15} />
                  </button>
                )}
              </div>
            ))}
          </div>
          {events.length < 5 && (
            <button onClick={addEvent} className="mt-2 inline-flex items-center gap-1 text-sm font-medium text-gold hover:underline">
              <Plus size={14} /> Add event
            </button>
          )}

          {error && (
            <p className="mt-3 rounded-lg border border-saffron/30 bg-saffron/10 px-3 py-2 text-sm text-saffron">{error}</p>
          )}

          <button onClick={run} disabled={loading} className="btn-primary mt-5 w-full">
            {loading ? (<><Loader2 size={16} className="animate-spin" /> Sweeping candidate times…</>) : (<><Clock size={16} /> Run Rectification</>)}
          </button>

          {/* Results */}
          {result && (
            <div className="mt-6">
              <div className="mb-3 flex items-center gap-2 text-sm text-indigo-ink/70">
                <span className="font-medium text-indigo-night">{result.candidates.length}</span> candidate
                time{result.candidates.length !== 1 ? "s" : ""} from {result.total_slots} distinct slots.
                {result.ai_available ? (
                  <span className="chip border-gold/40 bg-gold/15 text-[10px] text-gold"><Sparkles size={10} className="mr-1" /> AI-ranked</span>
                ) : (
                  <span className="chip border-gold-pale bg-ivory-100 text-[10px] text-indigo-ink/60">engine-scored</span>
                )}
              </div>
              {result.ai_summary && (
                <div className="mb-3 flex items-start gap-2 rounded-lg border border-gold-pale bg-ivory-100/70 p-3 text-sm text-indigo-ink/80">
                  <Sparkles size={15} className="mt-0.5 shrink-0 text-gold" />
                  <span>{result.ai_summary}</span>
                </div>
              )}
              <div className="space-y-3">
                {result.candidates.map((c, i) => (
                  <CandidateCard key={c.rep_local + i} c={c} best={i === 0} onApply={onApply} />
                ))}
              </div>
              <p className="mt-4 flex items-start gap-1.5 text-xs text-indigo-ink/45">
                <Info size={13} className="mt-0.5 shrink-0" />
                Rectification is probabilistic; corroborate the suggested time with additional events
                and physical/appearance indications before finalising.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function CandidateCard({
  c, best, onApply,
}: {
  c: RectifyCandidate;
  best: boolean;
  onApply: (h: number, m: number, s: number, label: string) => void;
}) {
  return (
    <div className={`rounded-xl border p-4 ${best ? "border-gold bg-gold/5" : "border-gold-pale/70 bg-white"}`}>
      <div className="flex flex-wrap items-center gap-2">
        {best && <CheckCircle2 size={16} className="text-gold" />}
        <span className="font-serif text-lg text-indigo-night">{c.rep_local}</span>
        <span className="text-xs text-indigo-ink/50">
          (slot {c.start_local}–{c.end_local})
        </span>
        {best && <span className="chip border-gold/40 bg-gold/15 text-[10px] text-gold">most probable</span>}
        <div className="ml-auto flex items-center gap-2">
          <div className="h-1.5 w-24 overflow-hidden rounded-full bg-ivory-200">
            <div className="h-full bg-gradient-to-r from-gold-soft to-gold" style={{ width: `${c.match_pct}%` }} />
          </div>
          <span className="text-xs font-medium text-indigo-ink/70">{c.match_pct}%</span>
        </div>
      </div>

      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-indigo-ink/60">
        <span>Lagna <strong className="text-indigo-night">{c.lagna_sign_name}</strong></span>
        <span>D9 {c.d9_lagna}</span>
        <span>D10 {c.d10_lagna}</span>
        <span>D7 {c.d7_lagna}</span>
      </div>

      {c.ai_note && (
        <p className="mt-2 rounded-md bg-ivory-100/70 px-2 py-1.5 text-xs text-indigo-ink/75">
          <Sparkles size={11} className="mr-1 inline text-gold" />{c.ai_note}
        </p>
      )}

      <ul className="mt-2 space-y-1">
        {c.events_fit.map((e, i) => (
          <li key={i} className="flex items-center gap-2 text-xs">
            <span className={`h-1.5 w-1.5 rounded-full ${e.points > 0 ? "bg-emerald-500" : "bg-indigo-ink/20"}`} />
            <span className="text-indigo-ink/70">
              {e.type} ({e.date}): {e.mahadasha || "—"}/{e.antardasha || "—"}
              {e.points > 0 && <span className="text-emerald-700"> · {e.matched.join("; ")}</span>}
            </span>
          </li>
        ))}
      </ul>

      <button
        onClick={() => onApply(c.hour, c.minute, c.second, `${c.rep_local} (rectified)`)}
        className={`mt-3 ${best ? "btn-primary" : "btn-ghost"} w-full sm:w-auto`}
      >
        <CheckCircle2 size={15} /> Apply {c.rep_local}
      </button>
    </div>
  );
}

const pad = (n: number) => String(n).padStart(2, "0");
