import { NextRequest, NextResponse } from "next/server";
import type { Kundali } from "@/lib/types";
import { curateChart, languageRule, PREDICT_SYSTEM_PROMPT } from "@/lib/curate";
import { hasLLM, llmComplete } from "@/lib/llm";

export const runtime = "nodejs";

/**
 * AI synthesis layer — detailed Parashara reading.
 *
 * STRICT ZERO-MATH RULE: this route receives the already-computed Kundali JSON
 * and passes a curated, faithful subset to the LLM. The model is explicitly
 * forbidden from computing or altering any planetary position, degree, house,
 * dasha date or chart — it only interprets what the Swiss Ephemeris engine
 * produced. If no API key is configured the route reports unavailability and
 * the client falls back to the deterministic rule-based reading.
 */
export async function POST(req: NextRequest) {
  let body: { kundali?: Kundali };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "invalid JSON" }, { status: 400 });
  }
  if (!body.kundali) {
    return NextResponse.json({ error: "missing kundali" }, { status: 400 });
  }

  if (!hasLLM()) {
    return NextResponse.json(
      { available: false, reason: "No LLM API key configured; using rule-based layer." },
      { status: 200 },
    );
  }

  const payload = curateChart(body.kundali);
  const user =
    "Here is the pre-computed Kundali JSON (current_date is today's date). Produce the complete Detailed Parashara Hora Horoscope Report — all eight sections, in order — per your rules. Do not recompute anything.\n\n```json\n" +
    JSON.stringify(payload, null, 2) +
    "\n```";

  try {
    // The full eight-section report is written for depth and runs long, and
    // thinking tokens count against max_tokens too; 128k is the model's
    // output ceiling (streamed), leaving room for both.
    const text = await llmComplete(
      PREDICT_SYSTEM_PROMPT + languageRule(body.kundali.meta.lang), user, 128000);
    return NextResponse.json({ available: true, markdown: text });
  } catch (e) {
    return NextResponse.json(
      { available: false, reason: "LLM request failed", detail: String(e) },
      { status: 200 },
    );
  }
}
