import { NextRequest, NextResponse } from "next/server";
import { llmComplete, hasLLM } from "@/lib/llm";
import { curateVarshaphal, languageRule, tokenBudget, VARSHAPHAL_SYSTEM_PROMPT } from "@/lib/curate";
import type { Kundali } from "@/lib/types";

export const runtime = "nodejs";

export async function POST(req: NextRequest) {
  let body: { kundali?: Kundali };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "invalid JSON" }, { status: 400 });
  }
  if (!body.kundali) return NextResponse.json({ error: "missing kundali" }, { status: 400 });
  if (!body.kundali.varshaphal) {
    return NextResponse.json({ available: false, reason: "No Varshaphal data in this chart." });
  }
  if (!hasLLM()) {
    return NextResponse.json({ available: false, reason: "No LLM API key configured; showing the computed annual chart." });
  }

  const lang = body.kundali.meta.lang;
  const user =
    "Here is the pre-computed Varshaphal JSON (current_date is today's date). Write the complete period-by-period Varshaphal synthesis per your rules. Do not recompute anything.\n\n```json\n" +
    JSON.stringify(curateVarshaphal(body.kundali), null, 2) +
    "\n```";
  try {
    const markdown = await llmComplete(
      VARSHAPHAL_SYSTEM_PROMPT + languageRule(lang), user, tokenBudget(8000, lang));
    return NextResponse.json({ available: true, markdown });
  } catch (e) {
    return NextResponse.json({ available: false, reason: "LLM request failed", detail: String(e) });
  }
}
