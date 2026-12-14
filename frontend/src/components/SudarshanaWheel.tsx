"use client";

import type { SudarshanaRing } from "@/lib/types";
import { useT } from "@/i18n";

const SIGN_ABBR = ["Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"];
const SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"];

function pt(r: number, deg: number): [number, number] {
  const a = ((deg - 90) * Math.PI) / 180;
  return [150 + r * Math.cos(a), 150 + r * Math.sin(a)];
}

/** Three concentric rings (inner Lagna, middle Moon, outer Sun) over twelve fixed sign
 *  sectors clockwise from Aries at the top; numbers are houses from each ring's base. */
export default function SudarshanaWheel({ rings }: { rings: SudarshanaRing[] }) {
  const T = useT();
  const radii: [number, number][] = [[38, 70], [70, 102], [102, 134]];
  return (
    <svg viewBox="0 0 300 300" className="mx-auto w-full max-w-[340px]" role="img" aria-label={T.t("sp.sud.title")}>
      {rings.map((ring, ri) => {
        const [r0, r1] = radii[ri];
        return Array.from({ length: 12 }, (_, i) => {
          const [x0, y0] = pt(r1, i * 30);
          const [x1, y1] = pt(r1, i * 30 + 30);
          const [x2, y2] = pt(r0, i * 30 + 30);
          const [x3, y3] = pt(r0, i * 30);
          const [hx, hy] = pt((r0 + r1) / 2, i * 30 + 15);
          const active = i === ring.sign_index;
          const house = ((i - ring.base_sign_index + 12) % 12) + 1;
          const ringName = ring.ring === "Lagna" ? T.term("term", "Lagna") : T.term("planet", ring.ring);
          return (
            <g key={`${ring.ring}-${i}`} data-active={active ? ring.ring : undefined}>
              <title>{`${ringName} · ${T.term("sign", SIGNS[i])} · ${T.t("sp.house")} ${house}`}</title>
              <path
                d={`M${x0},${y0} A${r1},${r1} 0 0,1 ${x1},${y1} L${x2},${y2} A${r0},${r0} 0 0,0 ${x3},${y3} Z`}
                fill={active ? "#e9c46a" : "#fbf7ec"}
                stroke="#c9a86a"
                strokeWidth={0.8}
              />
              <text x={hx} y={hy + 3} fontSize={8} textAnchor="middle" fill="#3b3561" fontWeight={house === 1 ? 700 : 400}>
                {house}
              </text>
            </g>
          );
        });
      })}
      {SIGN_ABBR.map((ab, i) => {
        const [x, y] = pt(144, i * 30 + 15);
        return (
          <text key={ab} x={x} y={y + 3} fontSize={7.5} textAnchor="middle" fill="#6b6690">
            {T.lang === "en" ? ab : i + 1}
          </text>
        );
      })}
      {rings.map((r, n) => (
        <text key={r.ring} x={150} y={150 - 10 + 11 * n} fontSize={7.5} textAnchor="middle" fill="#3b3561">
          {r.ring === "Lagna" ? T.term("term", "Lagna") : T.term("planet", r.ring)}
        </text>
      ))}
    </svg>
  );
}
