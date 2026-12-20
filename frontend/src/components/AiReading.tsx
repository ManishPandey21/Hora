"use client";

import { appPath } from "@/lib/appPath";


import { Info, Loader2, Sparkles } from "lucide-react";
import { renderMarkdown } from "@/lib/markdown";
import { useT } from "@/i18n";

export type AiState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "unavailable"; reason: string }
  | { status: "done"; markdown: string };

/** POST to an AI route and map the reply onto an AiState. */
export async function fetchReading(route: string, body: unknown): Promise<AiState> {
  try {
    const res = await fetch(appPath(route), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (data.available && data.markdown) return { status: "done", markdown: data.markdown };
    return { status: "unavailable", reason: data.reason || data.error || res.statusText };
  } catch (e) {
    return { status: "unavailable", reason: String(e) };
  }
}

/** The body of an AI reading: spinner, fallback note or the rendered Markdown. */
export default function AiReading({ state, testId }: { state: AiState; testId?: string }) {
  const T = useT();
  if (state.status === "idle") return null;
  return (
    <div className="card p-6" data-testid={testId}>
      {state.status === "loading" && (
        <div className="flex items-center gap-2 text-sm text-indigo-ink/70">
          <Loader2 size={16} className="animate-spin text-gold" /> {T.t("sp.aiLoading")}
        </div>
      )}
      {state.status === "unavailable" && (
        <div className="flex items-start gap-2 rounded-lg border border-gold-pale bg-ivory-100 p-3 text-sm text-indigo-ink/80">
          <Info size={16} className="mt-0.5 shrink-0 text-gold" />
          <span>{state.reason} {T.t("sp.aiFallback")}</span>
        </div>
      )}
      {state.status === "done" && (
        <div>
          <div className="mb-3 flex items-center gap-2 text-xs uppercase tracking-wide text-gold">
            <Sparkles size={14} /> {T.t("sp.aiHeader")}
          </div>
          {renderMarkdown(state.markdown)}
        </div>
      )}
    </div>
  );
}
