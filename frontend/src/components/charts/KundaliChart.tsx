"use client";

import { useState } from "react";
import { PLANET_ABBR, PLANET_COLOR, SIGN_ABBR, SIGNS } from "@/lib/astro";
import { useT } from "@/i18n";

export interface Placement {
  name: string;        // "Sun".."Ketu" or "Ascendant"
  signIndex: number;   // 0..11
  house: number;       // 1..12 within this chart
  retrograde?: boolean;
  combust?: boolean;
}

export interface ChartProps {
  style: "north" | "south";
  lagnaSign: number;
  placements: Placement[];
  details?: Record<string, { line1: string; line2?: string }>;
  title?: string;
  size?: number;
}

// --- North Indian: house-fixed region centroids in a 320 box ---------------
const NORTH_POS: Record<number, { cx: number; cy: number }> = {
  1: { cx: 160, cy: 82 },
  2: { cx: 82, cy: 30 },
  3: { cx: 30, cy: 82 },
  4: { cx: 86, cy: 160 },
  5: { cx: 30, cy: 238 },
  6: { cx: 82, cy: 292 },
  7: { cx: 160, cy: 232 },
  8: { cx: 238, cy: 292 },
  9: { cx: 290, cy: 238 },
  10: { cx: 234, cy: 160 },
  11: { cx: 290, cy: 82 },
  12: { cx: 238, cy: 30 },
};

// --- South Indian: fixed sign -> grid cell (row, col) ----------------------
const SOUTH_CELL: Record<number, { r: number; c: number }> = {
  11: { r: 0, c: 0 }, 0: { r: 0, c: 1 }, 1: { r: 0, c: 2 }, 2: { r: 0, c: 3 },
  3: { r: 1, c: 3 }, 4: { r: 2, c: 3 }, 5: { r: 3, c: 3 },
  6: { r: 3, c: 2 }, 7: { r: 3, c: 1 }, 8: { r: 3, c: 0 },
  9: { r: 2, c: 0 }, 10: { r: 1, c: 0 },
};

interface Tip {
  x: number;
  y: number;
  name: string;
  line1: string;
  line2?: string;
}

function PlanetLabel({
  p,
  onEnter,
  onLeave,
}: {
  p: Placement;
  onEnter: (e: React.MouseEvent, p: Placement) => void;
  onLeave: () => void;
}) {
  const T = useT();
  const abbr =
    T.lang === "en" ? PLANET_ABBR[p.name] ?? p.name.slice(0, 2) : T.term("planet_abbr", p.name);
  const color = PLANET_COLOR[p.name] ?? "#1e1b4b";
  const isAsc = p.name === "Ascendant";
  return (
    <tspan
      onMouseEnter={(e) => onEnter(e, p)}
      onMouseMove={(e) => onEnter(e, p)}
      onMouseLeave={onLeave}
      style={{ cursor: "default", fontWeight: isAsc ? 700 : 600 }}
      fill={color}
    >
      {abbr}
      {p.retrograde && !isAsc ? (
        <tspan fontSize="8" dy="-4" fill={color}>
          ℞
        </tspan>
      ) : null}
      {p.combust ? (
        <tspan fontSize="8" dy={p.retrograde ? "4" : "0"} fill="#c25e2a">
          ○
        </tspan>
      ) : null}
    </tspan>
  );
}

export default function KundaliChart({
  style,
  lagnaSign,
  placements,
  details = {},
  title,
  size = 340,
}: ChartProps) {
  const T = useT();
  const [tip, setTip] = useState<Tip | null>(null);

  const onEnter = (e: React.MouseEvent, p: Placement) => {
    const box = (e.currentTarget as SVGElement).ownerSVGElement?.getBoundingClientRect();
    if (!box) return;
    const d = details[p.name];
    setTip({
      x: e.clientX - box.left,
      y: e.clientY - box.top,
      name: p.name,
      line1: d?.line1 ?? "",
      line2: d?.line2,
    });
  };
  const onLeave = () => setTip(null);

  // group placements by house (north) or sign (south)
  const byHouse: Record<number, Placement[]> = {};
  const bySign: Record<number, Placement[]> = {};
  for (const p of placements) {
    (byHouse[p.house] ??= []).push(p);
    (bySign[p.signIndex] ??= []).push(p);
  }

  return (
    <div className="relative select-none">
      {title && (
        <div className="mb-2 text-center text-xs font-semibold uppercase tracking-widest text-gold">
          {title}
        </div>
      )}
      <svg
        viewBox="0 0 320 320"
        width={size}
        height={size}
        className="mx-auto block"
        role="img"
        aria-label={style === "north" ? T.t("overview.chartAriaNorth") : T.t("overview.chartAriaSouth")}
      >
        <rect x="1" y="1" width="318" height="318" rx="4"
          fill="#fffdf7" stroke="#b08d3f" strokeWidth="1.5" />
        {style === "north" ? (
          <NorthFrame />
        ) : (
          <SouthFrame lagnaSign={lagnaSign} />
        )}

        {/* Sign numbers + planets */}
        {style === "north"
          ? Object.entries(NORTH_POS).map(([hStr, pos]) => {
              const h = Number(hStr);
              const signIdx = (lagnaSign + (h - 1)) % 12;
              const list = byHouse[h] ?? [];
              return (
                <g key={h}>
                  <text
                    x={pos.cx}
                    y={pos.cy - 14}
                    textAnchor="middle"
                    fontSize="9"
                    fill="#b08d3f"
                    fontWeight={600}
                  >
                    {signIdx + 1}
                  </text>
                  <PlanetStack list={list} cx={pos.cx} cy={pos.cy} onEnter={onEnter} onLeave={onLeave} />
                </g>
              );
            })
          : Object.entries(SOUTH_CELL).map(([siStr, cell]) => {
              const si = Number(siStr);
              const cs = 80; // cell size
              const cx = cell.c * cs + cs / 2;
              const cy = cell.r * cs + cs / 2;
              const list = bySign[si] ?? [];
              return (
                <g key={si}>
                  <text x={cell.c * cs + 6} y={cell.r * cs + 14} fontSize="8" fill="#b08d3f">
                    {T.lang === "en" ? SIGN_ABBR[si] : T.term("sign", SIGNS[si])}
                  </text>
                  <PlanetStack list={list} cx={cx} cy={cy + 4} onEnter={onEnter} onLeave={onLeave} />
                </g>
              );
            })}
      </svg>

      {tip && (
        <div
          className="planet-tip absolute z-20 rounded-lg border border-gold-pale bg-indigo-night px-3 py-2 text-[11px] leading-snug text-ivory-50 shadow-lg"
          style={{
            left: Math.min(tip.x + 10, size - 120),
            top: Math.max(tip.y - 10, 0),
            maxWidth: 180,
          }}
        >
          <div className="font-semibold text-gold-pale">{T.termLabel("planet", tip.name)}</div>
          <div>{tip.line1}</div>
          {tip.line2 && <div className="text-ivory-200/80">{tip.line2}</div>}
        </div>
      )}
    </div>
  );
}

function PlanetStack({
  list,
  cx,
  cy,
  onEnter,
  onLeave,
}: {
  list: Placement[];
  cx: number;
  cy: number;
  onEnter: (e: React.MouseEvent, p: Placement) => void;
  onLeave: () => void;
}) {
  if (list.length === 0) return null;
  // Wrap up to 3 per row for crowded houses.
  const perRow = 3;
  const rows: Placement[][] = [];
  for (let i = 0; i < list.length; i += perRow) rows.push(list.slice(i, i + perRow));
  const lineH = 13;
  const startY = cy - ((rows.length - 1) * lineH) / 2;
  return (
    <>
      {rows.map((row, ri) => (
        <text
          key={ri}
          x={cx}
          y={startY + ri * lineH}
          textAnchor="middle"
          fontSize="11"
          dominantBaseline="middle"
        >
          {row.map((p, i) => (
            <PlanetLabel key={p.name + i} p={p} onEnter={onEnter} onLeave={onLeave} />
          )).reduce((acc: React.ReactNode[], el, i) => {
            if (i > 0) acc.push(<tspan key={`s${i}`}> </tspan>);
            acc.push(el);
            return acc;
          }, [])}
        </text>
      ))}
    </>
  );
}

function NorthFrame() {
  return (
    <g stroke="#c9a86a" strokeWidth="1" fill="none">
      {/* diagonals */}
      <line x1="1" y1="1" x2="319" y2="319" />
      <line x1="319" y1="1" x2="1" y2="319" />
      {/* diamond (side midpoints) */}
      <polygon points="160,1 319,160 160,319 1,160" />
    </g>
  );
}

function SouthFrame({ lagnaSign }: { lagnaSign: number }) {
  const T = useT();
  const cs = 80;
  const lines = [];
  for (let i = 1; i < 4; i++) {
    lines.push(<line key={`h${i}`} x1="0" y1={i * cs} x2="320" y2={i * cs} stroke="#c9a86a" strokeWidth="1" />);
    lines.push(<line key={`v${i}`} x1={i * cs} y1="0" x2={i * cs} y2="320" stroke="#c9a86a" strokeWidth="1" />);
  }
  // Mask the central 2x2 (it is the title area, no sign)
  const center = <rect x={cs} y={cs} width={cs * 2} height={cs * 2} fill="#fffdf7" stroke="none" />;
  // Lagna marker: a diagonal slash in the lagna sign's cell
  const cell = SOUTH_CELL[lagnaSign];
  const marker = cell ? (
    <line
      x1={cell.c * cs + 4}
      y1={cell.r * cs + 4}
      x2={cell.c * cs + 22}
      y2={cell.r * cs + 22}
      stroke="#c25e2a"
      strokeWidth="1.5"
    />
  ) : null;
  return (
    <g>
      {center}
      {lines}
      {marker}
      <text x="160" y="155" textAnchor="middle" fontSize="12" fill="#b08d3f" fontWeight={600}>
        ॐ
      </text>
      <text x="160" y="172" textAnchor="middle" fontSize="8" fill="#b08d3f">
        {T.t("overview.southIndian")}
      </text>
    </g>
  );
}
