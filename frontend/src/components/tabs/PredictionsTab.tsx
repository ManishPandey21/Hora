"use client";

import { useState } from "react";
import { Sparkles, BookOpen, Loader2, Info } from "lucide-react";
import type { Kundali } from "@/lib/types";
import { renderMarkdown } from "@/lib/markdown";

export default function PredictionsTab({
  k,
  aiText,
  setAiText,
}: {
  k: Kundali;
  aiText: string | null;
  setAiText: (v: string | null) => void;
}) {
  const [aiMode, setAiMode] = useState(false);
  const [aiStatus, setAiStatus] = useState<"idle" | "loading" | "unavailable" | "done">(
    aiText ? "done" : "idle",
  );
  const [aiReason, setAiReason] = useState("");

  const runAI = async () => {
    setAiMode(true);
    if (aiText || aiStatus === "loading") return;
    setAiStatus("loading");
    try {
      const res = await fetch("/api/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ kundali: k }),
      });
      const data = await res.json();
      if (data.available && data.markdown) {
        setAiText(data.markdown);
        setAiStatus("done");
      } else {
        setAiStatus("unavailable");
        setAiReason(data.reason || "AI layer unavailable.");
      }
    } catch (e) {
      setAiStatus("unavailable");
      setAiReason(String(e));
    }
  };

  const preds = k.predictions;

  return (
    <div className="space-y-5">
      {/* Layer toggle */}
      <div className="card flex flex-wrap items-center gap-3 p-4 no-print">
        <span className="text-xs font-medium uppercase tracking-wide text-indigo-ink/55">
          Reading layer
        </span>
        <div className="inline-flex rounded-lg border border-gold-pale bg-white p-0.5">
          <button
            onClick={() => setAiMode(false)}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition ${
              !aiMode ? "bg-indigo-ink text-ivory-50" : "text-indigo-ink/70"
            }`}
          >
            <BookOpen size={14} /> Rule-based (BPHS)
          </button>
          <button
            onClick={runAI}
            className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition ${
              aiMode ? "bg-indigo-ink text-ivory-50" : "text-indigo-ink/70"
            }`}
          >
            <Sparkles size={14} /> AI synthesis
          </button>
        </div>
        <span className="text-xs text-indigo-ink/45">
          Both layers read only the pre-computed chart — never raw birth data.
        </span>
      </div>

      {!aiMode ? (
        <div className="space-y-4">
          <div className="card bg-ivory-100/60 p-5">
            <p className="text-sm italic leading-relaxed text-indigo-ink/80">{preds.summary}</p>
          </div>
          {Object.entries(preds.areas).map(([area, lines]) => (
            <div key={area} className="card p-5">
              <h3 className="mb-3 font-serif text-lg text-indigo-night">{area}</h3>
              <ul className="space-y-2">
                {lines.map((line, i) => (
                  <li key={i} className="flex gap-2 text-sm leading-relaxed text-indigo-ink/85">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-gold" />
                    <span>{line}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      ) : (
        <div className="card p-6">
          {aiStatus === "loading" && (
            <div className="flex items-center gap-2 text-sm text-indigo-ink/70">
              <Loader2 size={16} className="animate-spin text-gold" />
              Synthesising a Parashara reading from the computed chart…
            </div>
          )}
          {aiStatus === "unavailable" && (
            <div className="space-y-3">
              <div className="flex items-start gap-2 rounded-lg border border-gold-pale bg-ivory-100 p-3 text-sm text-indigo-ink/80">
                <Info size={16} className="mt-0.5 shrink-0 text-gold" />
                <span>
                  {aiReason} The deterministic rule-based reading remains fully available — switch
                  back to it above. To enable AI synthesis, set an LLM API key in the server env.
                </span>
              </div>
            </div>
          )}
          {aiStatus === "done" && aiText && (
            <div>
              <div className="mb-3 flex items-center gap-2 text-xs uppercase tracking-wide text-gold">
                <Sparkles size={14} /> AI synthesis · grounded strictly in the computed chart
              </div>
              {renderMarkdown(aiText)}
            </div>
          )}
        </div>
      )}

      <p className="text-xs leading-relaxed text-indigo-ink/45">
        Predictions describe classical tendencies and timing per Brihat Parashara Hora Shastra;
        they are for reflection and cultural interest, not deterministic forecasts, and are not a
        substitute for professional advice.
      </p>
    </div>
  );
}
