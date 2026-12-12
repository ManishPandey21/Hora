import { NextRequest, NextResponse } from "next/server";
import { llmComplete, hasLLM } from "@/lib/llm";
import type { Kundali } from "@/lib/types";
import { languageRule, tokenBudget } from "@/lib/curate";

export const runtime = "nodejs";

const SYSTEM = `You are an expert Vedic astrologer (Jyotishi) grounded strictly in Brihat Parashara Hora Shastra.
You are given a PRE-COMPUTED chart including the functional benefic/malefic/yogakaraka/maraka classification for the Lagna and a rule-based remedy scaffold. NEVER recompute any placement, dignity or classification — treat all values as exact ground truth.
Write a personalised, empathetic remedies (Upaya) section. ABSOLUTE RULES:
- Recommend gemstones ONLY for functional benefics / the Yogakaraka; explicitly WARN against gemstones of functional malefics and marakas, naming them.
- Tie each mantra and charity (daana) recommendation to a specific weak or afflicted planet and say why (debility, combustion, enemy sign, dusthana).
- Keep remedies traditional and optional; never fatalistic; no medical/financial directives.
Return clean Markdown under these H3 headings:
### Overview
### Gemstones (Ratna)
### Mantras & Worship
### Daana (Charity)
### Precautions
End with a one-line note that remedies harmonise rather than guarantee outcomes.`;

function curate(k: Kundali) {
  return {
    lagna: { sign: k.lagna.sign, lord: k.lagna.lord },
    functional: k.functional,
    planets: k.planets
      .filter((p) => p.name !== "Ascendant")
      .map((p) => ({
        planet: p.name, sign: p.sign, house: p.house,
        dignity: p.dignity?.status, retrograde: p.retrograde, combust: p.combust,
      })),
    rule_based_remedies: k.remedies,
  };
}

export async function POST(req: NextRequest) {
  let body: { kundali?: Kundali };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "invalid JSON" }, { status: 400 });
  }
  if (!body.kundali) return NextResponse.json({ error: "missing kundali" }, { status: 400 });

  if (!hasLLM()) {
    return NextResponse.json({ available: false, reason: "No LLM API key configured; using rule-based remedies." });
  }

  try {
    const lang = body.kundali.meta.lang;
    const markdown = await llmComplete(
      SYSTEM + languageRule(lang),
      "Pre-computed chart + remedy scaffold:\n```json\n" +
        JSON.stringify(curate(body.kundali), null, 2) + "\n```",
      tokenBudget(2000, lang),
    );
    return NextResponse.json({ available: true, markdown });
  } catch (e) {
    return NextResponse.json({ available: false, reason: "LLM request failed", detail: String(e) });
  }
}
