import { NextRequest, NextResponse } from "next/server";
import { llmComplete, hasLLM } from "@/lib/llm";
import { languageRule, tokenBudget } from "@/lib/curate";
import { curateBcp, curateBnn, curateKp, curatePrashna, curateSudarshana, isAiMethod, PRASHNA_VERDICT_RULE, SYSTEM_PROMPTS } from "@/lib/specialized";
import type { Kundali, Prashna } from "@/lib/types";

export const runtime = "nodejs";

/** AI readings for the specialized systems: POST /api/predictions/{bcp|sudarshana|bnn|kp|prashna}.
 *  The engine has already computed everything; the model only interprets curated JSON. */
export async function POST(req: NextRequest, { params }: { params: Promise<{ method: string }> }) {
  const { method } = await params;
  if (!isAiMethod(method)) {
    return NextResponse.json({ error: `unknown method: ${method}` }, { status: 404 });
  }
  let body: { kundali?: Kundali; prashna?: Prashna; question?: string; lang?: string };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "invalid JSON" }, { status: 400 });
  }

  let payload: unknown;
  let lang: string | undefined;
  if (method === "prashna") {
    if (!body.prashna) return NextResponse.json({ error: "missing prashna chart" }, { status: 400 });
    const question = (body.question ?? "").trim();
    if (!question) return NextResponse.json({ error: "missing question" }, { status: 400 });
    try {
      payload = curatePrashna(body.prashna, question);
    } catch {
      return NextResponse.json({ error: "malformed prashna chart" }, { status: 400 });
    }
    lang = body.lang;
  } else {
    if (!body.kundali) return NextResponse.json({ error: "missing kundali" }, { status: 400 });
    try {
      payload = method === "bcp" ? curateBcp(body.kundali)
        : method === "bnn" ? curateBnn(body.kundali)
        : method === "kp" ? curateKp(body.kundali)
        : curateSudarshana(body.kundali);
    } catch {
      return NextResponse.json({ error: "malformed kundali" }, { status: 400 });
    }
    lang = body.kundali.meta?.lang;
    if (!payload && method === "kp" && body.kundali.kp?.available === false) {
      return NextResponse.json({ available: false, reason: "KP is not available this close to the poles." });
    }
    if (!payload) {
      return NextResponse.json({ available: false, reason: "This chart has no specialized-systems data; recalculate it." });
    }
  }
  if (!hasLLM()) {
    return NextResponse.json({ available: false, reason: "No LLM API key configured; showing the computed factors." });
  }

  const user =
    "Here is the pre-computed JSON. Write the reading per your rules. Do not recompute anything.\n\n```json\n" +
    JSON.stringify(payload, null, 2) +
    "\n```";
  try {
    const markdown = await llmComplete(SYSTEM_PROMPTS[method] + languageRule(lang) + (method === "prashna" && languageRule(lang) ? PRASHNA_VERDICT_RULE : ""), user, tokenBudget(3000, lang));
    return NextResponse.json({ available: true, markdown });
  } catch (e) {
    return NextResponse.json({ available: false, reason: "LLM request failed", detail: String(e) });
  }
}
