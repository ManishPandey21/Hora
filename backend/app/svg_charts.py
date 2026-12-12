"""
Server-side SVG generator for the PDF report: North & South Indian charts.
Mirrors the frontend KundaliChart geometry so the PDF matches the web UI.
"""

from __future__ import annotations

from .engine import constants as C
from .i18n import get_lang, term, t

ABBR = {
    "Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me", "Jupiter": "Ju",
    "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke", "Ascendant": "La",
}
COLOR = {
    "Sun": "#c25e2a", "Moon": "#5b6ea8", "Mars": "#b23b3b", "Mercury": "#2f8f6b",
    "Jupiter": "#b08d3f", "Venus": "#a05a9e", "Saturn": "#4a4a6a",
    "Rahu": "#6b5b4a", "Ketu": "#7a6a5a", "Ascendant": "#1e1b4b",
}
SIGN_ABBR = ["Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"]

NORTH_POS = {
    1: (160, 82), 2: (82, 30), 3: (30, 82), 4: (86, 160), 5: (30, 238), 6: (82, 292),
    7: (160, 232), 8: (238, 292), 9: (290, 238), 10: (234, 160), 11: (290, 82), 12: (238, 30),
}
SOUTH_CELL = {
    11: (0, 0), 0: (0, 1), 1: (0, 2), 2: (0, 3), 3: (1, 3), 4: (2, 3), 5: (3, 3),
    6: (3, 2), 7: (3, 1), 8: (3, 0), 9: (2, 0), 10: (1, 0),
}


def _abbr(n: str) -> str:
    if get_lang() == "en":
        return ABBR.get(n, n[:2])
    return term("planet_abbr", n)


def _sign_abbr(si: int) -> str:
    return SIGN_ABBR[si] if get_lang() == "en" else term("sign", C.SIGNS[si])


def _planet_tspans(names: list[str]) -> str:
    out = []
    for i, n in enumerate(names):
        sep = " " if i > 0 else ""
        out.append(f'<tspan fill="{COLOR.get(n, "#1e1b4b")}">{sep}{_abbr(n)}</tspan>')
    return "".join(out)


def _stacked_text(names: list[str], cx: float, cy: float) -> str:
    if not names:
        return ""
    per_row = 3
    rows = [names[i:i + per_row] for i in range(0, len(names), per_row)]
    line_h = 13
    start_y = cy - (len(rows) - 1) * line_h / 2
    parts = []
    for ri, row in enumerate(rows):
        parts.append(
            f'<text x="{cx}" y="{start_y + ri * line_h}" text-anchor="middle" '
            f'font-size="11" font-weight="600" dominant-baseline="middle">{_planet_tspans(row)}</text>'
        )
    return "".join(parts)


def chart_svg(style: str, lagna_sign: int, placements: list[dict], title: str = "", size: int = 300) -> str:
    by_house: dict[int, list[str]] = {}
    by_sign: dict[int, list[str]] = {}
    for p in placements:
        by_house.setdefault(p["house"], []).append(p["name"])
        by_sign.setdefault(p["sign_index"], []).append(p["name"])

    body = []
    body.append('<rect x="1" y="1" width="318" height="318" rx="4" fill="#fffdf7" stroke="#b08d3f" stroke-width="1.5"/>')

    if style == "north":
        body.append('<g stroke="#c9a86a" stroke-width="1" fill="none">'
                    '<line x1="1" y1="1" x2="319" y2="319"/>'
                    '<line x1="319" y1="1" x2="1" y2="319"/>'
                    '<polygon points="160,1 319,160 160,319 1,160"/></g>')
        for h, (cx, cy) in NORTH_POS.items():
            sign_idx = (lagna_sign + (h - 1)) % 12
            body.append(f'<text x="{cx}" y="{cy - 14}" text-anchor="middle" font-size="9" '
                        f'fill="#b08d3f" font-weight="600">{sign_idx + 1}</text>')
            body.append(_stacked_text(by_house.get(h, []), cx, cy))
    else:
        cs = 80
        for i in range(1, 4):
            body.append(f'<line x1="0" y1="{i*cs}" x2="320" y2="{i*cs}" stroke="#c9a86a" stroke-width="1"/>')
            body.append(f'<line x1="{i*cs}" y1="0" x2="{i*cs}" y2="320" stroke="#c9a86a" stroke-width="1"/>')
        body.append(f'<rect x="{cs}" y="{cs}" width="{cs*2}" height="{cs*2}" fill="#fffdf7" stroke="none"/>')
        lc = SOUTH_CELL.get(lagna_sign)
        if lc:
            r, c = lc
            body.append(f'<line x1="{c*cs+4}" y1="{r*cs+4}" x2="{c*cs+22}" y2="{r*cs+22}" stroke="#c25e2a" stroke-width="1.5"/>')
        body.append('<text x="160" y="165" text-anchor="middle" font-size="11" fill="#b08d3f">' + t("pdf.south_indian") + '</text>')
        for si, (r, c) in SOUTH_CELL.items():
            cx = c * cs + cs / 2
            cy = r * cs + cs / 2
            body.append(f'<text x="{c*cs+6}" y="{r*cs+14}" font-size="8" fill="#b08d3f">{_sign_abbr(si)}</text>')
            body.append(_stacked_text(by_sign.get(si, []), cx, cy + 4))

    title_html = (f'<div style="text-align:center;font-size:10px;letter-spacing:1px;'
                  f'text-transform:uppercase;color:#b08d3f;margin-bottom:4px;">{title}</div>') if title else ""
    svg = (f'<svg viewBox="0 0 320 320" width="{size}" height="{size}" '
           f'xmlns="http://www.w3.org/2000/svg">{"".join(body)}</svg>')
    return f'<div class="chart">{title_html}{svg}</div>'


def d1_placements(kundali: dict) -> list[dict]:
    return [
        {"name": p["name"], "sign_index": p["sign_index"],
         "house": 1 if p["name"] == "Ascendant" else p["house"], "retrograde": p.get("retrograde", False)}
        for p in kundali["planets"]
    ]


def varga_placements(kundali: dict, varga: str) -> list[dict]:
    v = kundali["vargas"].get(varga)
    if not v:
        return []
    out = [{"name": n, "sign_index": vp["sign_index"], "house": vp["house"],
            "retrograde": vp.get("retrograde", False)} for n, vp in v["planets"].items()]
    out.append({"name": "Ascendant", "sign_index": v["lagna_sign"], "house": 1})
    return out
