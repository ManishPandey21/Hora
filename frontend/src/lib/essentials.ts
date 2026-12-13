// Pure helpers behind the "Essentials" summary card (unit-tested in tests/essentials.test.mjs).
import type { AssessedYoga, DashaTree, YogaAssessment } from "./types";

/** The three highest-scoring yogas, active or awaiting; doshas are left out. */
export function topYogas(a: Pick<YogaAssessment, "yogas"> | undefined, n = 3): AssessedYoga[] {
  if (!a) return [];
  const all = [...a.yogas.active_now, ...a.yogas.strong_awaiting, ...a.yogas.softened_awaiting];
  return all.sort((x, y) => y.score - x.score).slice(0, n);
}

export interface RunningDasha {
  md: string;
  ad: string | null;
  pd: string | null;
  mdEnd: string;
  adEnd: string | null;
}

/** The running Vimshottari lords with the end dates of the Mahadasha and Antardasha. */
export function runningDasha(d: Pick<DashaTree, "active" | "mahadashas">): RunningDasha | null {
  const md = d.mahadashas.find((m) => m.active);
  if (!d.active.mahadasha || !md) return null;
  const ad = (md.antardashas ?? []).find((a) => a.active);
  return { md: d.active.mahadasha, ad: d.active.antardasha, pd: d.active.pratyantardasha, mdEnd: md.end, adEnd: ad?.end ?? null };
}
