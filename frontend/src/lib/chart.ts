import type { Kundali, VargaChart } from "./types";
import type { Placement } from "@/components/charts/KundaliChart";
import { makeTranslator, type Translator } from "@/i18n";

const EN = makeTranslator("en");

export interface ChartModel {
  lagnaSign: number;
  placements: Placement[];
  details: Record<string, { line1: string; line2?: string }>;
}

/** D1 (Rashi) chart with full tooltip detail from the primary planet list. */
export function d1Model(k: Kundali, T: Translator = EN): ChartModel {
  const placements: Placement[] = [];
  const details: Record<string, { line1: string; line2?: string }> = {};
  for (const p of k.planets) {
    placements.push({
      name: p.name,
      signIndex: p.sign_index,
      house: p.house,
      retrograde: p.retrograde,
      combust: p.combust,
    });
    const dig = p.dignity?.status ? ` · ${T.term("dignity", p.dignity.status)}` : "";
    const flags = [p.retrograde ? T.t("overview.tip.retro") : "", p.combust ? T.t("overview.tip.combust") : ""]
      .filter(Boolean)
      .join(", ");
    details[p.name] = {
      line1: `${T.term("sign", p.sign)} ${p.dms} · ${T.t("overview.tip.house", { n: p.house })}`,
      line2: `${T.term("nakshatra", p.nakshatra)} ${T.t("overview.tip.pada", { n: p.pada })}${dig}${flags ? " · " + flags : ""}`,
    };
  }
  return { lagnaSign: k.lagna.sign_index, placements, details };
}

/** Any varga (D2/D9/D10) chart, placements from the varga sign mapping. */
export function vargaModel(v: VargaChart, T: Translator = EN): ChartModel {
  const placements: Placement[] = [];
  const details: Record<string, { line1: string; line2?: string }> = {};
  for (const [name, vp] of Object.entries(v.planets)) {
    placements.push({
      name,
      signIndex: vp.sign_index,
      house: vp.house,
      retrograde: vp.retrograde,
    });
    details[name] = { line1: `${T.term("sign", vp.sign)} · ${T.t("overview.tip.house", { n: vp.house })}`, line2: `${T.term("varga", v.name)} (${v.varga})` };
  }
  // Add the varga Lagna as an Ascendant marker
  placements.push({ name: "Ascendant", signIndex: v.lagna_sign, house: 1 });
  details["Ascendant"] = { line1: T.t("overview.tip.lagna", { sign: T.term("sign", v.lagna_sign_name) }), line2: `${T.term("varga", v.name)} (${v.varga})` };
  return { lagnaSign: v.lagna_sign, placements, details };
}
