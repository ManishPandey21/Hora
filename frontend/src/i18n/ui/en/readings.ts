// English UI strings for the "readings" area; keys are prefixed "readings.".
export const readings = {
  // Shared
  "readings.ruleBased": "Rule-based (BPHS)",
  "readings.aiSynthesis": "AI synthesis",
  "readings.aiLayerUnavailable": "AI layer unavailable.",

  // Predictions
  "readings.predReadingLayer": "Reading layer",
  "readings.predLayerHint": "Both layers read only the pre-computed chart — never raw birth data.",
  "readings.predAiLoading": "Synthesising a Parashara reading from the computed chart…",
  "readings.predAiFallback": "The deterministic rule-based reading remains fully available — switch back to it above. To enable AI synthesis, set an LLM API key in the server env.",
  "readings.predAiHeader": "AI synthesis · grounded strictly in the computed chart",
  "readings.predDisclaimer": "Predictions describe classical tendencies and timing per Brihat Parashara Hora Shastra; they are for reflection and cultural interest, not deterministic forecasts, and are not a substitute for professional advice.",

  // Remedies
  "readings.remNone": "No remedies available.",
  "readings.remLayer": "Remedies layer",
  "readings.remLayerHint": "Functional benefics/malefics are classified first — gems only for benefics.",
  "readings.remFunctionalNature": "Functional Nature — {lagna} Lagna (lord {lord})",
  "readings.remAiLoading": "Composing personalised remedies…",
  "readings.remAiFallback": "The rule-based remedies below remain available — switch back above.",
  "readings.remAiHeader": "AI synthesis · grounded in the computed classification",
  "readings.remRecommendedGems": "Recommended Gemstones",
  "readings.remNoGem": "No gemstone strongly indicated.",
  "readings.remPriority": "★ priority",
  "readings.remWear": "wear {day}",
  "readings.remGemCautions": "Gemstone Cautions",
  "readings.remNoCautions": "No specific cautions.",
  "readings.remAvoid": "Avoid {stone}",
  "readings.remMantras": "Mantras & Worship",
  "readings.remNoMantra": "No planet strongly indicated for mantra remedies.",
  "readings.remPurposeStrengthen": "strengthen",
  "readings.remPurposePacify": "pacify",
  "readings.remDaana": "Daana (Charity)",
  "readings.remNoDaana": "No specific charity strongly indicated.",
  "readings.remDonate": "donate {items} on {day}.",
} satisfies Record<string, string>;
