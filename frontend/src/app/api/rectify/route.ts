import { NextRequest, NextResponse } from "next/server";
import { llmComplete, hasLLM } from "@/lib/llm";
import { languageRule, tokenBudget } from "@/lib/curate";
import type { RectifyCandidate } from "@/lib/types";

export const runtime = "nodejs";

const BACKEND = process.env.BACKEND_URL || "http://localhost:8000";

const SYSTEM = `You are an expert Vedic astrologer performing birth-time rectification strictly by Brihat Parashara Hora Shastra.
You are given CANDIDATE birth times already computed by a Swiss Ephemeris engine, each with its D1/D9/D10/D7 Lagna and, for every life event, the Mahadasha and Antardasha lords active on that date. You are also given the dated life events.
NEVER recompute any time, chart, dasha or date — treat all values as exact.
Evaluate which candidate best fits the events using classical significators: marriage → 7th lord, Venus, D9; career/job/promotion → 10th lord, Sun/Saturn/Mercury, D10; childbirth → 5th lord, Jupiter, D7; property → 4th lord, Mars/Saturn; relocation → 4th/12th, Moon/Rahu. A strong fit is when the Antardasha (and ideally Mahadasha) lord on the event date rules or signifies the relevant house.
Return STRICT JSON only, no prose outside it:
{"best_rep_local":"HH:MM:SS","summary":"2-3 sentence overall justification","candidates":[{"rep_local":"HH:MM:SS","note":"one-line event-by-event justification"}]}`;

export async function POST(req: NextRequest) {
  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "invalid JSON body" }, { status: 400 });
  }

  // 1) Pure-math candidates from the Python engine.
  let data: {
    candidates: RectifyCandidate[];
    events: { type: string; date: string }[];
    best_index: number | null;
    [k: string]: unknown;
  };
  try {
    const res = await fetch(`${BACKEND}/api/rectify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      cache: "no-store",
    });
    const text = await res.text();
    data = text ? JSON.parse(text) : {};
    if (!res.ok) {
      return NextResponse.json(data, { status: res.status });
    }
  } catch (e) {
    return NextResponse.json(
      { error: "Could not reach the calculation engine for rectification.", detail: String(e) },
      { status: 502 },
    );
  }

  // 2) Optional LLM refinement — fed ONLY the pre-computed candidate summaries.
  if (!hasLLM() || !data.candidates?.length) {
    return NextResponse.json({ ...data, ai_available: false });
  }

  const compact = data.candidates.map((c) => ({
    rep_local: c.rep_local,
    lagna: c.lagna_sign_name,
    d9: c.d9_lagna,
    d10: c.d10_lagna,
    d7: c.d7_lagna,
    engine_score: c.score,
    events: c.events_fit.map((e) => ({
      event: e.type, date: e.date, mahadasha: e.mahadasha,
      antardasha: e.antardasha, significators: e.significators,
    })),
  }));

  const lang = (body as { lang?: string }).lang;
  try {
    const out = await llmComplete(
      SYSTEM + languageRule(lang, { json: true }),
      "Life events:\n" + JSON.stringify(data.events, null, 2) +
        "\n\nCandidates:\n```json\n" + JSON.stringify(compact, null, 2) + "\n```",
      tokenBudget(1500, lang),
    );
    const parsed = safeJson(out);
    if (parsed) {
      const noteByTime: Record<string, string> = {};
      (parsed.candidates || []).forEach((c: { rep_local: string; note: string }) => {
        noteByTime[c.rep_local] = c.note;
      });
      data.candidates.forEach((c) => {
        if (noteByTime[c.rep_local]) c.ai_note = noteByTime[c.rep_local];
      });
      // Re-order so the AI's best pick leads, if it named one.
      if (parsed.best_rep_local) {
        const idx = data.candidates.findIndex((c) => c.rep_local === parsed.best_rep_local);
        if (idx > 0) {
          const [best] = data.candidates.splice(idx, 1);
          data.candidates.unshift(best);
        }
      }
      return NextResponse.json({
        ...data, best_index: 0, ai_available: true, ai_summary: parsed.summary || "",
      });
    }
  } catch {
    // fall through to math-only result
  }
  return NextResponse.json({ ...data, ai_available: false });
}

function safeJson(s: string): any | null {
  try {
    const m = s.match(/\{[\s\S]*\}/);
    return m ? JSON.parse(m[0]) : null;
  } catch {
    return null;
  }
}
