import { NextRequest, NextResponse } from "next/server";
import type { Kundali } from "@/lib/types";

export const runtime = "nodejs";

/**
 * AI synthesis layer.
 *
 * STRICT ZERO-MATH RULE: this route receives the already-computed Kundali JSON
 * and passes a curated, faithful subset to the LLM. The model is explicitly
 * forbidden from computing or altering any planetary position, degree, house,
 * dasha date or chart — it only interprets what the Swiss Ephemeris engine
 * produced. If no API key is configured the route reports unavailability and
 * the client falls back to the deterministic rule-based reading.
 */

const SYSTEM_PROMPT = `You are an expert Vedic astrologer (Jyotishi) grounded strictly in the Brihat Parashara Hora Shastra (BPHS / Parashara system).

ABSOLUTE RULES:
1. You are given a PRE-COMPUTED chart as JSON. NEVER compute, infer, re-derive, "correct" or second-guess any planetary longitude, degree, sign, nakshatra, pada, house, dignity, dasha period or date. Treat every number in the JSON as exact ground truth.
2. Interpret ONLY what is in the JSON. Do not invent placements that are not present.
3. Ground every statement in classical BPHS logic: cite the specific house, house-lord, sign dignity, yoga, or active dasha that justifies it. Reference houses by number and their karakatva (significations), planets by their role as karaka and as house-lord.
4. Be cohesive, warm, empathetic and balanced. Acknowledge strengths and challenges honestly; never fatalistic, never alarmist. Astrology describes tendencies and timing, not certainties.
5. Do NOT give medical, legal, or financial directives. Frame remedies, if any, as traditional and optional.

OUTPUT: Return clean Markdown organised under these exact H3 headings, each 2-4 sentences, specific to THIS chart:
### Personality & Lagna
### Career (10th House)
### Wealth (2nd & 11th)
### Relationships (7th & Navamsha)
### Current Dasha Effects
### Synthesis
End with a one-line classical note on the single most defining feature of the chart.`;

function curate(k: Kundali) {
  const planets = k.planets
    .filter((p) => p.name !== "Ascendant")
    .map((p) => ({
      planet: p.name,
      sign: p.sign,
      degree: p.dms,
      house: p.house,
      nakshatra: p.nakshatra,
      pada: p.pada,
      retrograde: p.retrograde,
      combust: p.combust,
      dignity: p.dignity?.status,
    }));
  return {
    lagna: {
      sign: k.lagna.sign,
      degree: k.lagna.dms,
      nakshatra: k.lagna.nakshatra,
      pada: k.lagna.pada,
      lord: k.lagna.lord,
    },
    ayanamsa: k.meta.ayanamsa,
    planets,
    house_lords: k.house_lords,
    yogas: k.yogas.filter((y) => y.present).map((y) => ({
      name: y.name, planets: y.planets, basis: y.basis,
    })),
    dasha: {
      active_mahadasha: k.dasha.active.mahadasha,
      active_antardasha: k.dasha.active.antardasha,
      active_pratyantardasha: k.dasha.active.pratyantardasha,
      moon_nakshatra: k.dasha.moon_nakshatra,
    },
    navamsha_d9: k.vargas?.D9
      ? {
          lagna: k.vargas.D9.lagna_sign_name,
          planets: Object.fromEntries(
            Object.entries(k.vargas.D9.planets).map(([n, v]) => [n, v.sign]),
          ),
        }
      : undefined,
  };
}

async function callAnthropic(payload: object): Promise<string> {
  const key = process.env.ANTHROPIC_API_KEY!;
  const model = process.env.ANTHROPIC_MODEL || "claude-sonnet-5-5";
  const res = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: {
      "x-api-key": key,
      "anthropic-version": "2023-06-01",
      "content-type": "application/json",
    },
    body: JSON.stringify({
      model,
      max_tokens: 2000,
      system: SYSTEM_PROMPT,
      messages: [
        {
          role: "user",
          content:
            "Here is the pre-computed Parashara chart JSON. Interpret it per your rules. Do not recompute anything.\n\n```json\n" +
            JSON.stringify(payload, null, 2) +
            "\n```",
        },
      ],
    }),
  });
  if (!res.ok) throw new Error(`Anthropic ${res.status}: ${await res.text()}`);
  const data = await res.json();
  return (data.content ?? []).map((c: { text?: string }) => c.text ?? "").join("");
}

async function callOpenAI(payload: object): Promise<string> {
  const key = process.env.OPENAI_API_KEY!;
  const model = process.env.OPENAI_MODEL || "gpt-4o";
  const res = await fetch("https://api.openai.com/v1/chat/completions", {
    method: "POST",
    headers: { authorization: `Bearer ${key}`, "content-type": "application/json" },
    body: JSON.stringify({
      model,
      temperature: 0.7,
      max_tokens: 2000,
      messages: [
        { role: "system", content: SYSTEM_PROMPT },
        {
          role: "user",
          content:
            "Here is the pre-computed Parashara chart JSON. Interpret it per your rules. Do not recompute anything.\n\n```json\n" +
            JSON.stringify(payload, null, 2) +
            "\n```",
        },
      ],
    }),
  });
  if (!res.ok) throw new Error(`OpenAI ${res.status}: ${await res.text()}`);
  const data = await res.json();
  return data.choices?.[0]?.message?.content ?? "";
}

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

  const hasAnthropic = !!process.env.ANTHROPIC_API_KEY;
  const hasOpenAI = !!process.env.OPENAI_API_KEY;
  if (!hasAnthropic && !hasOpenAI) {
    return NextResponse.json(
      { available: false, reason: "No LLM API key configured; using rule-based layer." },
      { status: 200 },
    );
  }

  const payload = curate(body.kundali);
  try {
    const text = hasAnthropic ? await callAnthropic(payload) : await callOpenAI(payload);
    return NextResponse.json({ available: true, markdown: text });
  } catch (e) {
    return NextResponse.json(
      { available: false, reason: "LLM request failed", detail: String(e) },
      { status: 200 },
    );
  }
}
