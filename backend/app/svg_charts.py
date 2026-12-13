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


# WeasyPrint draws SVG text without complex-script shaping (Indic vowel signs
# come apart), so outside English the chart's words are HTML laid over the SVG.
_PX = 230 / 320  # CSS size of .chart svg over its viewBox


def _overlay(html_text: str, x: float, y: float, size: float, color: str = "#1e1b4b",
             weight: str = "600", anchor: str = "middle") -> str:
    fs = size * _PX
    top = y * _PX - fs * 0.75
    if anchor == "middle":
        pos = f"left:{x * _PX - 45:.1f}px;width:90px;text-align:center;"
    else:
        pos = f"left:{x * _PX:.1f}px;text-align:left;"
    return (f'<div style="position:absolute;{pos}top:{top:.1f}px;font-size:{fs:.2f}px;'
            f'line-height:1.4;white-space:nowrap;color:{color};font-weight:{weight};'
            f"font-family:'Noto Sans Devanagari','Noto Sans Telugu','Noto Sans Tamil','Noto Sans Kannada', 'Noto Sans Malayalam', 'Noto Sans Bengali', 'Noto Sans Gujarati',sans-serif;\">"
            f"{html_text}</div>")


def _stacked_text(names: list[str], cx: float, cy: float, overlay: list[str] | None = None) -> str:
    if not names:
        return ""
    per_row = 3
    rows = [names[i:i + per_row] for i in range(0, len(names), per_row)]
    line_h = 13
    start_y = cy - (len(rows) - 1) * line_h / 2
    parts = []
    for ri, row in enumerate(rows):
        if overlay is not None:
            spans = " ".join(f'<span style="color:{COLOR.get(n, "#1e1b4b")}">{_abbr(n)}</span>' for n in row)
            overlay.append(_overlay(spans, cx, start_y + ri * line_h, 11))
            continue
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

    overlay: list[str] | None = None if get_lang() == "en" else []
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
            body.append(_stacked_text(by_house.get(h, []), cx, cy, overlay))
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
        if overlay is None:
            body.append('<text x="160" y="165" text-anchor="middle" font-size="11" fill="#b08d3f">' + t("pdf.south_indian") + '</text>')
        else:
            overlay.append(_overlay(t("pdf.south_indian"), 160, 161, 11, "#b08d3f", "normal"))
        for si, (r, c) in SOUTH_CELL.items():
            cx = c * cs + cs / 2
            cy = r * cs + cs / 2
            if overlay is None:
                body.append(f'<text x="{c*cs+6}" y="{r*cs+14}" font-size="8" fill="#b08d3f">{_sign_abbr(si)}</text>')
            else:
                overlay.append(_overlay(_sign_abbr(si), c * cs + 6, r * cs + 11, 8, "#b08d3f", "normal", "start"))
            body.append(_stacked_text(by_sign.get(si, []), cx, cy + 4, overlay))

    title_html = (f'<div style="text-align:center;font-size:10px;letter-spacing:1px;'
                  f'text-transform:uppercase;color:#b08d3f;margin-bottom:4px;">{title}</div>') if title else ""
    svg = (f'<svg viewBox="0 0 320 320" width="{size}" height="{size}" '
           f'xmlns="http://www.w3.org/2000/svg">{"".join(body)}</svg>')
    if overlay:
        svg = (f'<div style="position:relative;width:230px;height:230px;margin:0 auto;">'
               f'{svg}{"".join(overlay)}</div>')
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
