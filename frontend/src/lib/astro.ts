// Display helpers: planet glyphs/abbreviations, sign data, colours, formatting.

export const PLANET_ABBR: Record<string, string> = {
  Sun: "Su", Moon: "Mo", Mars: "Ma", Mercury: "Me", Jupiter: "Ju",
  Venus: "Ve", Saturn: "Sa", Rahu: "Ra", Ketu: "Ke", Ascendant: "La",
};

export const PLANET_GLYPH: Record<string, string> = {
  Sun: "☉", Moon: "☽", Mars: "♂", Mercury: "☿", Jupiter: "♃",
  Venus: "♀", Saturn: "♄", Rahu: "☊", Ketu: "☋", Ascendant: "Asc",
};

export const SIGNS = [
  "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
  "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
];

export const SIGN_ABBR = [
  "Ar", "Ta", "Ge", "Cn", "Le", "Vi",
  "Li", "Sc", "Sg", "Cp", "Aq", "Pi",
];

export const SIGN_GLYPH = [
  "♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓",
];

// Benefic/malefic tint for planet chips (muted, serene).
export const PLANET_COLOR: Record<string, string> = {
  Sun: "#c25e2a",
  Moon: "#5b6ea8",
  Mars: "#b23b3b",
  Mercury: "#2f8f6b",
  Jupiter: "#b08d3f",
  Venus: "#a05a9e",
  Saturn: "#4a4a6a",
  Rahu: "#6b5b4a",
  Ketu: "#7a6a5a",
  Ascendant: "#1e1b4b",
};

export function signNumber(signIndex: number): number {
  return signIndex + 1; // 1..12
}

export function dignityBadge(status: string): { label: string; cls: string } {
  const map: Record<string, string> = {
    Exalted: "bg-emerald-100 text-emerald-800 border-emerald-300",
    Moolatrikona: "bg-amber-100 text-amber-800 border-amber-300",
    "Own Sign": "bg-sky-100 text-sky-800 border-sky-300",
    Debilitated: "bg-rose-100 text-rose-800 border-rose-300",
  };
  const cls =
    map[status] ||
    (status.includes("Enemy")
      ? "bg-rose-50 text-rose-700 border-rose-200"
      : status.includes("Friend")
      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
      : "bg-ivory-200 text-indigo-ink border-gold-pale");
  return { label: status, cls };
}

export function fmtDate(iso: string): string {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  return d.toLocaleDateString(undefined, {
    year: "numeric", month: "short", day: "numeric",
  });
}

export function fmtDateYear(iso: string): string {
  const d = new Date(iso);
  return isNaN(d.getTime()) ? iso : String(d.getUTCFullYear());
}
