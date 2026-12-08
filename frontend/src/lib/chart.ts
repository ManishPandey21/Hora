import type { Kundali, VargaChart } from "./types";
import type { Placement } from "@/components/charts/KundaliChart";

export interface ChartModel {
  lagnaSign: number;
  placements: Placement[];
  details: Record<string, { line1: string; line2?: string }>;
}

/** D1 (Rashi) chart with full tooltip detail from the primary planet list. */
export function d1Model(k: Kundali): ChartModel {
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
    const dig = p.dignity?.status ? ` · ${p.dignity.status}` : "";
    const flags = [p.retrograde ? "Retro" : "", p.combust ? "Combust" : ""]
      .filter(Boolean)
      .join(", ");
    details[p.name] = {
      line1: `${p.sign} ${p.dms} · H${p.house}`,
      line2: `${p.nakshatra} p${p.pada}${dig}${flags ? " · " + flags : ""}`,
    };
  }
  return { lagnaSign: k.lagna.sign_index, placements, details };
}

/** Any varga (D2/D9/D10) chart, placements from the varga sign mapping. */
export function vargaModel(v: VargaChart): ChartModel {
  const placements: Placement[] = [];
  const details: Record<string, { line1: string; line2?: string }> = {};
  for (const [name, vp] of Object.entries(v.planets)) {
    placements.push({
      name,
      signIndex: vp.sign_index,
      house: vp.house,
      retrograde: vp.retrograde,
    });
    details[name] = { line1: `${vp.sign} · H${vp.house}`, line2: `${v.name} (${v.varga})` };
  }
  // Add the varga Lagna as an Ascendant marker
  placements.push({ name: "Ascendant", signIndex: v.lagna_sign, house: 1 });
  details["Ascendant"] = { line1: `${v.lagna_sign_name} Lagna`, line2: `${v.name} (${v.varga})` };
  return { lagnaSign: v.lagna_sign, placements, details };
}
