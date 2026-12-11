"""
Multi-page HTML report assembler for the complete PDF export.

Consumes the engine-produced Kundali JSON (never recomputes astronomy) and
renders: cover/birth profile, vector charts (D1/D9/D10/D7), core data tables,
yogas & doshas, full predictions, and personalised remedies.
"""

from __future__ import annotations

import html
import re
from datetime import datetime

from . import svg_charts

_CSS = """
@page { size: A4; margin: 15mm 14mm; @bottom-center { content: "Jyotish Kundali — page " counter(page) " of " counter(pages); font-size: 8px; color: #9a8a5a; } }
* { box-sizing: border-box; }
body { font-family: Georgia, 'Times New Roman', serif; color: #1e1b4b; font-size: 11px; line-height: 1.5; }
h1 { font-size: 26px; margin: 0 0 4px; color: #1e1b4b; }
h2 { font-size: 16px; color: #2a2560; border-bottom: 1.5px solid #c9a86a; padding-bottom: 4px; margin: 0 0 10px; }
h3 { font-size: 12.5px; color: #2a2560; margin: 10px 0 4px; }
.section { page-break-inside: avoid; margin-bottom: 16px; }
.page-break { page-break-before: always; }
.muted { color: #6b6690; }
.gold { color: #b08d3f; }
.cover { text-align: center; padding-top: 40px; }
.cover .sub { font-size: 13px; color: #6b6690; letter-spacing: 1px; text-transform: uppercase; }
.rectified-badge { display: inline-block; background: #fff3e0; color: #c25e2a; border: 1px solid #e0b088; border-radius: 10px; padding: 2px 10px; font-size: 10px; font-family: sans-serif; }
.profile { margin: 24px auto 0; width: 70%; border-collapse: collapse; }
.profile td { padding: 7px 10px; border-bottom: 1px solid #ecdfbf; font-size: 12px; }
.profile td:first-child { color: #6b6690; width: 40%; text-transform: uppercase; font-size: 9.5px; letter-spacing: .5px; font-family: sans-serif; }
table.data { width: 100%; border-collapse: collapse; font-family: sans-serif; font-size: 9.5px; }
table.data th { text-align: left; color: #6b6690; text-transform: uppercase; font-size: 8.5px; letter-spacing: .4px; border-bottom: 1px solid #c9a86a; padding: 4px 5px; }
table.data td { padding: 4px 5px; border-bottom: 1px solid #f0e8d2; }
table.data.md { margin: 6px 0 10px; page-break-inside: auto; }
table.data.md td { vertical-align: top; }
table.data.md tr { page-break-inside: avoid; }
h2.md { font-size: 14.5px; color: #2a2560; margin: 16px 0 5px; padding-bottom: 3px; border-bottom: 1px solid #e3d3a8; page-break-after: avoid; }
h3.md { page-break-after: avoid; }
h4.md { font-size: 11.5px; color: #2a2560; margin: 8px 0 3px; font-family: sans-serif; page-break-after: avoid; }
blockquote { margin: 6px 0; padding-left: 9px; border-left: 2px solid #c9a86a; color: #4a4570; font-style: italic; }
li.nested { margin-left: 16px; list-style-type: circle; }
hr { border: 0; border-top: 1px solid #e3d3a8; margin: 10px 0; }
code { font-family: monospace; font-size: .9em; background: #f7f0de; padding: 0 2px; }
.charts { display: flex; flex-wrap: wrap; gap: 10px; justify-content: center; }
.chart { width: 46%; text-align: center; margin-bottom: 8px; }
.chart svg { width: 230px; height: 230px; }
.card { border: 1px solid #e3d6b3; border-radius: 8px; padding: 9px 12px; margin-bottom: 8px; page-break-inside: avoid; }
.chip { display: inline-block; border-radius: 10px; padding: 1px 7px; font-size: 8.5px; font-family: sans-serif; border: 1px solid #ccc; margin-right: 3px; }
.chip.ben { background:#eafaf1; color:#1f7a4d; border-color:#bfe6cf; }
.chip.mal { background:#fdecec; color:#b23b3b; border-color:#eecaca; }
.chip.yk  { background:#fff6e0; color:#b08d3f; border-color:#e7d3a0; }
ul { margin: 4px 0 4px 16px; padding: 0; }
li { margin-bottom: 3px; }
.small { font-size: 9px; color: #8a82a8; }
.area { margin-bottom: 8px; }
"""


# --------------------------- tiny markdown -> html -------------------------- #
_TBL_ROW = re.compile(r"^\s*\|.*\|\s*$")
_TBL_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
_UL = re.compile(r"^\s*[-*+]\s+")
_OL = re.compile(r"^\s*\d+[.)]\s+")


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _md(md: str) -> str:
    """Markdown subset -> HTML for the PDF: headings, paragraphs, bullet and
    numbered lists, pipe tables, quotes, rules, bold/italic/code."""
    lines = md.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if _TBL_ROW.match(line) and i + 1 < len(lines) and _TBL_SEP.match(lines[i + 1]):
            head = _cells(line)
            i += 2
            rows = []
            while i < len(lines) and _TBL_ROW.match(lines[i]):
                rows.append(_cells(lines[i]))
                i += 1
            th = "".join(f"<th>{_inline(h)}</th>" for h in head)
            body = "".join(
                "<tr>" + "".join(f"<td>{_inline(r[j] if j < len(r) else '')}</td>"
                                 for j in range(len(head))) + "</tr>"
                for r in rows)
            out.append(f'<table class="data md"><thead><tr>{th}</tr></thead>'
                       f"<tbody>{body}</tbody></table>")
            continue
        if _UL.match(line) or _OL.match(line):
            ordered = bool(_OL.match(line)) and not _UL.match(line)
            rx = _OL if ordered else _UL
            items = []
            while i < len(lines) and rx.match(lines[i]):
                nested = ' class="nested"' if re.match(r"^\s{2,}", lines[i]) else ""
                items.append(f"<li{nested}>{_inline(rx.sub('', lines[i]))}</li>")
                i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>{''.join(items)}</{tag}>")
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            level = len(m.group(1))
            tag = "h2" if level <= 2 else ("h3" if level == 3 else "h4")
            out.append(f'<{tag} class="md">{_inline(m.group(2))}</{tag}>')
        elif re.match(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$", line):
            out.append("<hr/>")
        elif line.startswith(">"):
            out.append(f"<blockquote>{_inline(line.lstrip('> '))}</blockquote>")
        elif line.strip():
            out.append(f"<p>{_inline(line)}</p>")
        i += 1
    return "".join(out)


def _inline(t: str) -> str:
    t = html.escape(t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"(?<![*\w])\*([^*\s][^*]*)\*(?![*\w])", r"<em>\1</em>", t)
    t = re.sub(r"(?<![\w])_([^_]+)_(?![\w])", r"<em>\1</em>", t)
    return t


def _fmt_date(iso: str) -> str:
    try:
        return datetime.fromisoformat(iso.replace("Z", "")).strftime("%d %b %Y")
    except Exception:
        return iso


# ------------------------------- sections ----------------------------------- #
def _cover(k: dict, rectified: bool) -> str:
    m = k["meta"]
    tob = ""
    try:
        birth = datetime.fromisoformat(m["birth_utc"].replace("Z", ""))
        from datetime import timedelta
        local = birth + timedelta(hours=m["tz_offset_hours"])
        tob = local.strftime("%d %B %Y, %H:%M:%S")
    except Exception:
        tob = m["birth_utc"]
    badge = '<div class="rectified-badge">★ Rectified birth time</div>' if rectified else ""
    rows = [
        ("Name", html.escape(m.get("name") or "—")),
        ("Date &amp; Time of Birth", f"{tob} (local) {badge}"),
        ("Place", html.escape(m.get("place") or "—")),
        ("Coordinates", f"{m['latitude']:.4f}, {m['longitude']:.4f}"),
        ("Ayanamsa", f"{m['ayanamsa']} ({m['ayanamsa_value']}&deg;)"),
        ("Lagna (Ascendant)", f"{k['lagna']['sign']} {k['lagna']['dms']} &middot; {k['lagna']['nakshatra']} pada {k['lagna']['pada']}"),
        ("House system / Nodes", f"{m['house_system']} &middot; {'True' if m['node_type']=='true' else 'Mean'} node"),
    ]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in rows)
    return f"""
    <div class="cover">
      <div class="sub">Vedic Kundali &amp; Parashara (BPHS) Report</div>
      <h1>{html.escape(m.get('name') or 'Birth Chart')}</h1>
      <table class="profile">{tr}</table>
      <p class="small" style="margin-top:28px;">Computed with the Swiss Ephemeris (sidereal). Generated {datetime.utcnow().strftime('%d %b %Y')}.</p>
    </div>"""


def _charts(k: dict, style: str) -> str:
    charts = []
    charts.append(svg_charts.chart_svg(style, k["lagna"]["sign_index"], svg_charts.d1_placements(k), "D1 · Rashi"))
    for v, label in (("D9", "D9 · Navamsha"), ("D10", "D10 · Dashamsha"), ("D7", "D7 · Saptamsha")):
        if k["vargas"].get(v):
            charts.append(svg_charts.chart_svg(style, k["vargas"][v]["lagna_sign"], svg_charts.varga_placements(k, v), label))
    return f'<div class="section page-break"><h2>Charts</h2><div class="charts">{"".join(charts)}</div></div>'


def _planet_table(k: dict) -> str:
    rows = []
    for p in k["planets"]:
        dig = (p.get("dignity") or {}).get("status", "—")
        state = []
        if p.get("retrograde") and p["name"] != "Ascendant":
            state.append("R")
        if p.get("combust"):
            state.append("Combust")
        rows.append(
            f"<tr><td>{p['name']}</td><td>{p['sign']}</td><td>{p['dms']}</td>"
            f"<td>{1 if p['name']=='Ascendant' else p['house']}</td><td>{p['nakshatra']}</td>"
            f"<td>{p['pada']}</td><td>{dig}</td><td>{', '.join(state) or '—'}</td></tr>"
        )
    return f"""
    <div class="section"><h2>Planetary Positions</h2>
    <table class="data"><thead><tr>
    <th>Planet</th><th>Sign</th><th>Degree</th><th>House</th><th>Nakshatra</th><th>Pada</th><th>Dignity</th><th>State</th>
    </tr></thead><tbody>{''.join(rows)}</tbody></table></div>"""


def _dasha_table(k: dict) -> str:
    rows = []
    for md in k["dasha"]["mahadashas"]:
        act = " &#9733;" if md.get("active") else ""
        rows.append(
            f'<tr><td colspan="4" style="padding-top:7px;"><strong>{md["lord"]} Mahadasha</strong>{act} '
            f'<span class="muted">{_fmt_date(md["start"])} – {_fmt_date(md["end"])}</span></td></tr>'
        )
        for ad in md.get("antardashas", []):
            aact = " &#9733;" if ad.get("active") else ""
            rows.append(
                f'<tr><td style="padding-left:16px;">{md["lord"]} / {ad["lord"]}{aact}</td>'
                f'<td>{_fmt_date(ad["start"])}</td><td>{_fmt_date(ad["end"])}</td>'
                f'<td>{ad["years"]:.2f} yr</td></tr>'
            )
    return f"""
    <div class="section page-break"><h2>Vimshottari Dasha (Mahadasha &amp; Antardasha)</h2>
    <p class="small">Starting dasha {k['dasha']['start_lord']} &middot; balance {k['dasha']['balance_years']:.2f} yrs &middot; Moon in {k['dasha']['moon_nakshatra']}. &#9733; marks the currently active period.</p>
    <table class="data"><tbody>{''.join(rows)}</tbody></table></div>"""


def _yoga_card(y: dict, dosha: bool = False) -> str:
    def chip(p: str) -> str:
        roles = y.get("badges", {}).get(p, [])
        cls = "yk" if "Yogakaraka" in roles else "ben" if "Functional Benefic" in roles else \
            "mal" if "Functional Malefic" in roles else ""
        tip = f' ({", ".join(roles)})' if roles else ""
        return f'<span class="chip {cls}">{html.escape(p + tip)}</span>'
    chips = "".join(chip(p) for p in y["planets"])
    meta = []
    if y.get("band"):
        meta.append(f'{"Intensity" if dosha else "Strength"}: <strong>{y["band"]}</strong> ({y["score"]}/100)')
    if y.get("active"):
        meta.append("<strong>Active now</strong> — running " + html.escape(", ".join(y.get("active_levels", []))))
    elif y.get("season"):
        s = y["season"]
        verb = "Peaks in" if dosha else "Activates in"
        note = "" if s.get("pair") else " (one yoga planet's period)"
        meta.append(f'{verb} {html.escape(s["md"])}–{html.escape(s["ad"])}: {s["from"]} to {s["to"]}{note}')
    if y.get("reasons"):
        label = "Caveats" if y.get("band") == "Full" else "Softened by"
        meta.append(f"{label}: " + html.escape("; ".join(y["reasons"])))
    if y.get("cancel_reasons"):
        meta.append("Cancelled by: " + html.escape("; ".join(y["cancel_reasons"])))
    if y.get("cancel_rule_note"):
        meta.append(html.escape(y["cancel_rule_note"]))
    lines = "".join(f'<div style="margin-top:2px;">{m}</div>' for m in meta)
    return (f'<div class="card"><strong>{html.escape(y["name"])}</strong> {chips}{lines}'
            f'<div style="margin-top:3px;color:#555;">{html.escape(y["basis"])}</div></div>')


def _yogas(k: dict) -> str:
    a = k.get("yoga_assessment")
    if not a:
        cards = [_yoga_card(y) for y in k["yogas"] if y.get("present")]
        body = "".join(cards) or "<p>No major classical yogas detected by the current rule set.</p>"
        return f'<div class="section page-break"><h2>Yogas &amp; Doshas</h2>{body}</div>'
    groups = [("Active Now", a["yogas"]["active_now"]),
              ("Strong — Awaiting Season", a["yogas"]["strong_awaiting"]),
              ("Softened — Awaiting Season", a["yogas"]["softened_awaiting"])]
    parts = []
    for title, items in groups:
        if items:
            parts.append(f'<h3>{html.escape(title)} ({len(items)})</h3>' + "".join(_yoga_card(y) for y in items))
    if not parts:
        parts.append("<p>No major classical yogas detected by the current rule set.</p>")
    parts.append("<h3>Doshas to Note</h3>")
    if a["doshas"]["to_note"]:
        parts.append("".join(_yoga_card(y, dosha=True) for y in a["doshas"]["to_note"]))
    else:
        parts.append("<p><strong>No major uncancelled doshas detected.</strong></p>")
    if a["doshas"]["cancelled"]:
        parts.append(f'<h3>Cancelled / Neutralized ({len(a["doshas"]["cancelled"])})</h3>'
                     + "".join(_yoga_card(y, dosha=True) for y in a["doshas"]["cancelled"]))
    absent = [y for y in k["yogas"] if not y.get("present")]
    if absent:
        items = "".join(f'<li><strong>{html.escape(y["name"])}:</strong> {html.escape(y["basis"])}</li>' for y in absent)
        parts.append(f'<h3>Checked and not present</h3><ul>{items}</ul>')
    bl = a.get("baadhaka")
    rules = ("Strength blends Shadbala, D1 and D9 dignity, own Ashtakavarga bindus and combustion "
             "(Full ≥67, Half 34–66, Quarter ≤33). A yoga is active when one of its planets runs the "
             "current Mahadasha, Antardasha or Pratyantardasha.")
    if bl:
        rules += f" Baadhaka planet for this Lagna: {html.escape(str(bl))}."
    parts.append(f'<p style="font-size:8.5px;color:#666;">{rules}</p>')
    return f'<div class="section page-break"><h2>Yogas &amp; Doshas</h2>{"".join(parts)}</div>'


_ORD = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th", "9th", "10th", "11th", "12th"]
_SEVEN = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]


def _strength(k: dict) -> str:
    sb, bb = k.get("shadbala"), k.get("bhava_bala")
    if not sb or not bb:
        return ""
    rows = []
    for p in _SEVEN:
        v = sb["planets"][p]
        ok = v["strength_pct"] >= 100
        rows.append(
            f"<tr><td>{p}</td><td>{v['total_virupas']:.2f}</td><td><strong>{v['rupas']:.2f}</strong></td>"
            f"<td>{v['required_rupas']:.2f}</td>"
            f"<td style=\"color:{'#2f7d4f' if ok else '#b4532a'};font-weight:600\">{v['strength_pct']:.1f}%</td>"
            f"<td>{v['ishta_phala']:.2f}</td><td>{v['kashta_phala']:.2f}</td><td>{v['rank']}</td></tr>")
    main = ('<table class="data"><thead><tr><th>Planet</th><th>Shadbala</th><th>In rupas</th>'
            '<th>Required</th><th>% Strength</th><th>Ishta Phala</th><th>Kashta Phala</th><th>Rank</th>'
            f'</tr></thead><tbody>{"".join(rows)}</tbody></table>')
    crow = []
    for p in _SEVEN:
        v = sb["planets"][p]
        cells = "".join(f"<td>{v[c]:.2f}</td>" for c in
                        ("sthana", "dig", "kala", "chesta", "naisargika", "drik", "total_virupas"))
        crow.append(f"<tr><td>{p}</td>{cells}</tr>")
    comp = ('<h3>Shadbala components (virupas)</h3><table class="data"><thead><tr><th>Planet</th>'
            '<th>Sthana</th><th>Dig</th><th>Kala</th><th>Chesta</th><th>Naisargika</th><th>Drik</th>'
            f'<th>Total</th></tr></thead><tbody>{"".join(crow)}</tbody></table>')
    ctx = sb["context"]
    note = (f'<p class="small">Birth by {"day" if ctx["birth_by_day"] else "night"} &middot; Vara lord '
            f'{ctx["vara_lord"]} &middot; Hora lord {ctx["hora_lord"]} &middot; Tribhaga lord '
            f'{ctx["tribhaga_lord"]} &middot; Abda lord {ctx["abda_lord"]} &middot; Masa lord '
            f'{ctx["masa_lord"]}. 60 virupas = 1 rupa; % Strength is relative to the BPHS minimum.</p>')
    brow = "".join(
        f"<tr><td>{_ORD[r['house'] - 1]} ({html.escape(r['madhya_sign'])}, lord {r['lord']})</td>"
        f"<td>{r['total_virupas']:.2f}</td><td><strong>{r['rupas']:.2f}</strong></td>"
        f"<td>{r['lord_bala']:.2f}</td><td>{r['dig_bala']:.2f}</td><td>{r['drishti_bala']:.2f}</td>"
        f"<td>{r['rank']}</td></tr>" for r in bb["houses"])
    bhava = ('<h3>Bhava Bala (house strength)</h3><table class="data"><thead><tr><th>House</th>'
             '<th>Bhava Bala</th><th>In rupas</th><th>Lord\'s bala</th><th>Dig Bala</th><th>Drig Bala</th>'
             f'<th>Rank</th></tr></thead><tbody>{brow}</tbody></table>'
             f'<p class="small">Lord\'s Shadbala + Bhava Dig Bala + Bhava Drishti Bala, at '
             f'{html.escape(bb["bhava_madhya_method"])} bhava madhyas.</p>')
    return (f'<div class="section page-break"><h2>Shadbala &amp; Bhava Bala</h2>'
            f'<h3>Shadbala (six-fold planetary strength)</h3>{main}{note}{comp}{bhava}</div>')


_SIGN_ABBR = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"]


def _ashtakavarga(k: dict) -> str:
    av = k.get("ashtakavarga")
    if not av:
        return ""
    lag = av["lagna_sign"]
    head = "".join(f"<th>{h + 1}<br><span class=\"small\">{_SIGN_ABBR[(lag + h) % 12]}</span></th>"
                   for h in range(12))

    def cell(n: int, sav: bool = False) -> str:
        hi, lo = (28, 25) if sav else (5, 3)
        style = ("color:#2f7d4f;font-weight:600" if n >= hi else
                 "color:#b4532a;font-weight:600" if n < lo else "")
        return f'<td style="{style}">{n}</td>'

    rows = "".join(
        f"<tr><td>{p}</td>{''.join(cell(n) for n in av['bav'][p]['by_house'])}"
        f"<td><strong>{av['bav'][p]['total']}</strong></td></tr>" for p in _SEVEN)
    sav = (f"<tr><td><strong>SAV</strong></td>{''.join(cell(n, True) for n in av['sav']['by_house'])}"
           f"<td><strong>{av['sav']['total']}</strong></td></tr>")
    grid = (f'<table class="data"><thead><tr><th>Planet</th>{head}<th>Total</th></tr></thead>'
            f'<tbody>{rows}{sav}</tbody></table>'
            '<p class="small">Bindus by house from the Lagna. Green: BAV 5+ / SAV 28+; orange: BAV 0&ndash;2 / '
            'SAV below 25. SAV totals 337 (average 28 per house).</p>')
    prow = "".join(
        f"<tr><td>{p}</td><td>{v['total']}</td><td>{v['bindus_in_own_sign']}</td><td>{v['rasi_pinda']}</td>"
        f"<td>{v['graha_pinda']}</td><td><strong>{v['shodhya_pinda']}</strong></td></tr>"
        for p, v in ((p, av["bav"][p]) for p in _SEVEN))
    pinda = ('<h3>Shodhya Pinda</h3><table class="data"><thead><tr><th>Planet</th><th>BAV total</th>'
             '<th>Bindus where placed</th><th>Rasi Pinda</th><th>Graha Pinda</th><th>Shodhya Pinda</th>'
             f'</tr></thead><tbody>{prow}</tbody></table>'
             '<p class="small">After Trikona and Ekadhipatya Shodhana. Rasi multipliers 7, 10, 8, 4, 10, 5, 7, 8, 9, 5, '
             '11, 12 (Aries&ndash;Pisces); planet multipliers Sun 5, Moon 5, Mars 8, Mercury 5, Jupiter 10, '
             'Venus 7, Saturn 5.</p>')
    return (f'<div class="section page-break"><h2>Ashtakavarga</h2>'
            f'<h3>Bhinnashtakavarga &amp; Sarvashtakavarga</h3>{grid}{pinda}</div>')


def _varshaphal(k: dict) -> str:
    v = k.get("varshaphal")
    if not v:
        return ""
    vl, mu = v["varsha_lagna"], v["muntha"]
    facts = [
        ("Year", f"{v['year_number']} (after {v['completed_years']} completed years)"),
        ("Varsha Pravesh", f"{v['pravesh_local']} local ({v['weekday']}, "
                           f"{'day' if v['day_birth'] else 'night'}) &middot; next {v['next_pravesh_local']}"),
        ("Varsha Lagna", f"{vl['sign']} {vl['degree']:.2f}&deg; ({vl['nakshatra']}), lord {vl['lord']}"),
        ("Muntha", f"{mu['sign']} in house {mu['house']} "
                   f"({'favourable' if mu['favourable_house'] else 'unfavourable'}), lord {mu['lord']} in house {mu['lord_house']}"),
        ("Varsheshwara (Year lord)", f"<strong>{v['varsheshwara']}</strong> &mdash; {html.escape(v['varsheshwara_basis'])}"),
    ]
    facts_html = "".join(f"<tr><th style=\"text-align:left;width:30%\">{a}</th><td>{b}</td></tr>" for a, b in facts)
    prow = "".join(
        f"<tr><td>{p['name']}</td><td>{p['sign']}</td><td>{p['degree']:.2f}&deg;</td><td>{p['house']}</td>"
        f"<td>{p['nakshatra']}-{p['pada']}</td><td>{html.escape(p['dignity']['status'])}</td>"
        f"<td>{'R' if p['retrograde'] else ''}{' C' if p['combust'] else ''}</td></tr>" for p in v["planets"])
    planets = ('<h3>Annual chart (Varsha Kundali)</h3><table class="data"><thead><tr><th>Planet</th><th>Sign</th>'
               '<th>Degree</th><th>House</th><th>Nakshatra</th><th>Dignity</th><th>Flags</th></tr></thead>'
               f'<tbody>{prow}</tbody></table>')
    off = "".join(f"<tr><td>{o}</td><td>{p}</td></tr>" for o, p in v["panchadhikaris"].items())
    crow = "".join(
        f"<tr><td>{c['planet']}</td><td>{', '.join(c['offices'])}</td><td>{c['house_in_varsha']}</td>"
        f"<td>{c['aspect_to_lagna'] or 'none'}</td><td>{c['pancha_vargiya_bala']:.2f}</td></tr>" for c in v["candidates"])
    offices = ('<h3>Panchadhikaris &amp; Year lord</h3><table class="data"><thead><tr><th>Office</th><th>Planet</th>'
               f'</tr></thead><tbody>{off}</tbody></table>'
               '<table class="data"><thead><tr><th>Candidate</th><th>Offices</th><th>House</th>'
               f'<th>Tajika aspect to Lagna</th><th>Pancha-Vargiya Bala</th></tr></thead><tbody>{crow}</tbody></table>')
    brow = "".join(
        f"<tr><td>{n}</td>" + "".join(f"<td>{b[c]:.2f}</td>" for c in ("kshetra", "uchcha", "hadda", "drekkana", "navamsha"))
        + f"<td>{b['total']:.2f}</td><td><strong>{b['bala']:.2f}</strong></td><td>{b['class']}</td></tr>"
        for n, b in v["pancha_vargiya_bala"].items())
    bala = ('<h3>Pancha-Vargiya Bala</h3><table class="data"><thead><tr><th>Planet</th><th>Kshetra</th><th>Uchcha</th>'
            '<th>Hadda</th><th>Drekkana</th><th>Navamsha</th><th>Total</th><th>Bala (/4)</th><th>Class</th></tr></thead>'
            f'<tbody>{brow}</tbody></table>')
    mrow = "".join(
        f"<tr{' style=\"background:#fbf3dc\"' if m['current'] else ''}><td>{m['lord']}</td><td>{m['start']}</td>"
        f"<td>{m['end']}</td><td>{m['days']:.1f}</td></tr>" for m in v["mudda_dasha"])
    mudda = ('<h3>Mudda Dasha</h3><table class="data"><thead><tr><th>Lord</th><th>From</th><th>To</th><th>Days</th>'
             f'</tr></thead><tbody>{mrow}</tbody></table>'
             f'<p class="small">{html.escape(v["conventions"])} Varshaphal is the Tajika system, a later tradition '
             'used alongside Parashari astrology, not part of BPHS.</p>')
    return (f'<div class="section page-break"><h2>Varshaphal (Annual Chart)</h2>'
            f'<table class="data">{facts_html}</table>{planets}{offices}{bala}{mudda}</div>')


_VERDICT_COLOR = {"good": "#2f7d4f", "mildly good": "#2f7d4f", "mitigated": "#8a6d1f",
                  "mixed": "#8a6d1f", "difficult": "#b4532a"}


def _gochar(k: dict) -> str:
    g = k.get("gochar")
    if not g:
        return ""
    rows = []
    for p in g["planets"]:
        bav = "&ndash;" if p["bav_bindus"] is None else f"{p['bav_bindus']} ({p['bav_grade']})"
        kak = ("&ndash;" if p.get("kakshya_lord") is None else
               f"{p['kakshya_lord']} {'&#10003;' if p['kakshya_bindu'] else '&#10007;'}")
        vedha = f" by {', '.join(p['vedha_by'])}" if p["vedha_by"] else ""
        col = _VERDICT_COLOR.get(p["verdict"], "")
        rows.append(
            f"<tr><td>{p['planet']}</td><td>{p['sign']} {p['degree']:.2f}&deg;{' R' if p['retrograde'] else ''}</td>"
            f"<td>{p['house_from_moon']}</td><td>{p['house_from_lagna']}</td>"
            f"<td>{html.escape(p['classical'])}{html.escape(vedha)}</td><td>{bav}</td><td>{p['sav']}</td>"
            f"<td>{kak}</td><td style=\"color:{col};font-weight:600\">{p['verdict']}</td></tr>")
    ref = g["reference"]
    table = ('<table class="data"><thead><tr><th>Planet</th><th>Transit</th><th>From Moon</th><th>From Lagna</th>'
             '<th>Classical (Vedha)</th><th>Own BAV</th><th>SAV</th><th>Kakshya</th><th>Verdict</th></tr></thead>'
             f'<tbody>{"".join(rows)}</tbody></table>'
             f'<p class="small">Positions on {g["as_of"]}, counted from the natal Moon ({ref["moon_sign"]}) and '
             f'Lagna ({ref["lagna_sign"]}). Own BAV: the transiting planet\'s natal bindus in that sign (4+ helpful). '
             'Kakshya: &#10003; when the lord of the 3&deg;45&prime; sub-division gave a bindu.</p>')
    sat = g["saturn"]

    def spans(ws: list[dict]) -> str:
        return ", ".join(f"{w['from'] or 'before birth'} to {w['to'] or 'later'}"
                         + (" <strong>(now)</strong>" if w["current"] else "") for w in ws) or "none"
    sade_rows = "".join(
        f"<tr><td>{w['from'] or '&ndash;'}</td><td>{w['to'] or '&ndash;'}</td><td>"
        + "; ".join(f"{ph['phase']}: {ph['from']} to {ph['to']}" for ph in w["phases"])
        + f"</td><td>{'now' if w['current'] else ''}</td></tr>" for w in sat["sade_sati"])
    saturn = (f'<h3>Saturn cycles</h3><p>Current status: <strong>{sat["status"]}</strong> '
              f'(Saturn in house {sat["house_from_moon"]} from the Moon).</p>'
              '<table class="data"><thead><tr><th>Sade Sati from</th><th>To</th><th>Phases</th><th></th></tr></thead>'
              f'<tbody>{sade_rows}</tbody></table>'
              f'<p class="small">Kantaka (Ardhashtama) Shani: {spans(sat["kantaka_shani"])}. '
              f'Ashtama Shani: {spans(sat["ashtama_shani"])}.</p>')
    up = "".join(
        f"<tr><td>{u['date']}</td><td>{u['planet']}</td><td>{u['sign']}</td><td>{u['house_from_moon']}</td>"
        f"<td>{'favourable' if u['favourable_house'] else 'unfavourable'}</td>"
        f"<td>{u.get('bav_bindus', '&ndash;')}</td><td>{u['sav']}</td></tr>" for u in g["upcoming_ingresses"])
    upcoming = ('<h3>Upcoming sign changes (Jupiter, Saturn, Rahu, Ketu)</h3><table class="data"><thead><tr>'
                '<th>Date</th><th>Planet</th><th>Enters</th><th>From Moon</th><th>Gochar</th><th>Own BAV</th>'
                f'<th>SAV</th></tr></thead><tbody>{up}</tbody></table>')
    dbl = ", ".join(str(h) for h in g["double_transit_houses"]) or "none"
    return (f'<div class="section page-break"><h2>Gochar (Transits) with Ashtakavarga</h2>{table}'
            f'<p>Double transit (Jupiter and Saturn both influencing, from the Lagna): houses <strong>{dbl}</strong>.</p>'
            f'{saturn}{upcoming}<p class="small">{html.escape(g["conventions"])}</p></div>')


_NOW = ' style="background:#fbf3dc;font-weight:600"'


def _jaimini(k: dict) -> str:
    j = k.get("jaimini")
    if not j:
        return ""
    esc = html.escape
    krow = "".join(
        f"<tr><td><strong>{c['symbol']}</strong> {c['karaka']}</td><td>{c['planet']}</td>"
        f"<td>{c['advancement']:.2f}&deg;</td><td>{esc(c['signifies'])}</td></tr>" for c in j["chara_karakas"])
    km = j["karakamsa"]
    karakas = ('<h3>Chara Karakas</h3><table class="data"><thead><tr><th>Karaka</th><th>Planet</th>'
               f'<th>Advancement in sign</th><th>Signifies</th></tr></thead><tbody>{krow}</tbody></table>'
               f'<p class="small">Karakamsa (Atma Karaka {km["atmakaraka"]}\'s navamsha): <strong>{km["sign"]}</strong>, '
               f'house {km["house_in_d9"]} of D9; occupants: {", ".join(km["d9_occupants"]) or "none"}. '
               f'12th from Karakamsa ({km["twelfth_from_karakamsa"]}): '
               f'{", ".join(km["twelfth_occupants"]) or "empty"}. Rahu\'s advancement is counted from the sign\'s end.</p>')

    ap = j["arudha_padas"]
    charts = list(ap)
    arow = "".join(
        f"<tr><td><strong>{key}</strong> <span class=\"small\">{esc(ap['D1'][key]['signifies'])}</span></td>"
        + "".join(f"<td>{ap[c][key]['sign']} ({ap[c][key]['house']})</td>" for c in charts) + "</tr>"
        for key in ap["D1"])
    al = ap["D1"]["AL"]
    gains = "; ".join(f"{h}: {', '.join(ps) or 'empty'}" for h, ps in al.get("houses_from_al", {}).items())
    arudhas = ('<h3>Arudha Padas</h3><table class="data"><thead><tr><th>Pada</th>'
               + "".join(f"<th>{c}</th>" for c in charts)
               + f'</tr></thead><tbody>{arow}</tbody></table>'
               f'<p class="small">Sign (house from that chart\'s Lagna). AL in D1 holds '
               f'{", ".join(al.get("occupants", [])) or "no planet"}; from AL, {gains}.</p>')

    sl = j["special_lagnas"]
    lrow = "".join(
        f"<tr><td><strong>{key}</strong></td><td>{sl[key]['sign']} {sl[key]['degree']:.2f}&deg;</td>"
        f"<td>{sl[key]['house']}</td><td>{esc(sl[key]['signifies'])}</td></tr>" for key in ("HL", "GL", "SL"))
    y = j["yogada"]

    def ylist(rows: list[dict]) -> str:
        return "".join(f"<li><strong>{r['planet']}</strong>: {esc(r['basis'])}</li>" for r in rows) or "<li>None.</li>"
    notes = "".join(f'<p class="small">{esc(y[n])}</p>' for n in ("wealth_HL_note", "power_GL_note") if y.get(n))
    lagnas = ('<h3>Special Lagnas &amp; Yogada</h3><table class="data"><thead><tr><th>Lagna</th><th>Position</th>'
              f'<th>House</th><th>Signifies</th></tr></thead><tbody>{lrow}</tbody></table>'
              f'<p class="small">Sunrise {sl["sunrise_local"].replace("T", " ")} local (upper limb), Sun at '
              f'{sl["sun_at_sunrise"]:.2f}&deg;, {sl["minutes_from_sunrise"]:.1f} minutes before birth. '
              'HL moves 30&deg; an hour and GL 30&deg; per 24 minutes from the Sun at sunrise; SL adds the Moon\'s '
              'traversed fraction of its nakshatra to the Lagna.</p>'
              f'<p><strong>Wealth Yogada (HL and Lagna)</strong></p><ul>{ylist(y["wealth_HL"])}</ul>'
              f'<p><strong>Power Yogada (GL and Lagna)</strong></p><ul>{ylist(y["power_GL"])}</ul>'
              f'{notes}<p class="small">{esc(y["rule"])}</p>')

    nd = j["narayana_dasa"]
    drow = "".join(
        f"<tr{_NOW if p['is_current'] else ''}><td>{p['sign']}{' (now)' if p['is_current'] else ''}</td>"
        f"<td>{p['house_from_lagna']}</td><td>{p['years']}</td><td>{p['cycle']}</td><td>{p['start'][:10]}</td>"
        f"<td>{p['end'][:10]}</td><td>{', '.join(p['flags']) or '&ndash;'}</td></tr>" for p in nd["periods"])
    cur = next((p for p in nd["periods"] if p["is_current"]), None)
    antar = ""
    if cur:
        arow2 = "".join(
            f"<tr{_NOW if a['is_current'] else ''}><td>{a['sign']}{' (now)' if a['is_current'] else ''}</td>"
            f"<td>{a['start'][:10]}</td><td>{a['end'][:10]}</td><td>{', '.join(a['flags']) or '&ndash;'}</td></tr>"
            for a in cur["antardashas"])
        antar = (f'<h3>Antardashas of the {cur["sign"]} dasa</h3><table class="data"><thead><tr><th>Sign</th>'
                 f'<th>From</th><th>To</th><th>Flags</th></tr></thead><tbody>{arow2}</tbody></table>')
    narayana = (f'<h3>Narayana Dasa</h3><p>Starts from <strong>{nd["seed"]}</strong> ({nd["seed_is"]}), '
                f'running {nd["direction"]}. Two cycles of twelve signs.</p>'
                '<table class="data"><thead><tr><th>Dasa sign</th><th>House</th><th>Years</th><th>Cycle</th>'
                f'<th>From</th><th>To</th><th>Flags</th></tr></thead><tbody>{drow}</tbody></table>{antar}'
                '<p class="small">Flags: the sign holds or rasi-aspects the arudha or lagna named. A10 favours career, '
                'UL marriage, GL power and promotion, HL wealth, AL status.</p>')

    return (f'<div class="section page-break"><h2>Jaimini (P.V.R. Narasimha Rao)</h2>'
            f'{karakas}{arudhas}{lagnas}{narayana}<p class="small">{esc(j["note"])}</p></div>')


def _varshaphal_ai(md: str | None) -> str:
    if not md:
        return ""
    return (f'<div class="section page-break"><h2>Varshaphal — AI Synthesis</h2>'
            f'<p class="small">Period-by-period reading of the Tajika year through its Mudda Dasha '
            f'periods; every date comes from the computed chart.</p>{_md(md)}</div>')


def _predictions(k: dict, md: str | None) -> str:
    if md:
        return (f'<div class="section page-break"><h2>Detailed Parashara Hora Horoscope Report</h2>'
                f'{_md(md)}</div>')
    preds = k.get("predictions", {})
    areas = preds.get("areas", {})
    blocks = []
    if preds.get("summary"):
        blocks.append(f'<p><em>{html.escape(preds["summary"])}</em></p>')
    for area, lines in areas.items():
        items = "".join(f"<li>{html.escape(l)}</li>" for l in lines)
        blocks.append(f'<div class="area"><h3>{html.escape(area)}</h3><ul>{items}</ul></div>')
    return f'<div class="section page-break"><h2>Parashara Predictions</h2>{"".join(blocks)}</div>'


def _remedies(k: dict, md: str | None) -> str:
    if md:
        return f'<div class="section page-break"><h2>Remedies (Upayas)</h2>{_md(md)}</div>'
    r = k.get("remedies")
    if not r:
        return ""
    # Functional classification table
    frows = []
    for pl, fn in r["functional"].items():
        cls = "yk" if fn["is_yogakaraka"] else ("ben" if fn["nature"] == "Benefic" else ("mal" if fn["nature"] == "Malefic" else ""))
        label = fn["nature"] + (" / Maraka" if fn["is_maraka"] else "")
        frows.append(f'<tr><td>{pl}</td><td><span class="chip {cls}">{label}</span></td>'
                     f'<td>{", ".join(str(h) for h in fn["owned_houses"]) or "—"}</td></tr>')
    func_tbl = (f'<h3>Functional nature (for {html.escape(r["lagna"])} Lagna)</h3>'
                f'<table class="data"><thead><tr><th>Planet</th><th>Nature</th><th>Owns houses</th></tr></thead>'
                f'<tbody>{"".join(frows)}</tbody></table>')

    mantra_items = "".join(
        f'<li><strong>{m["planet"]}</strong> ({m["deity"]}) — <em>{html.escape(m["beej_mantra"])}</em>. '
        f'{html.escape(m["when"])}. <span class="small">{html.escape(m["reason"])}</span></li>'
        for m in r["mantras"]) or "<li>No planet strongly indicated for mantra remedies.</li>"

    daana_items = "".join(
        f'<li><strong>{d["planet"]}</strong>: donate {html.escape(d["items"])} on {html.escape(d["day"])}. '
        f'<span class="small">{html.escape(d["reason"])}</span></li>'
        for d in r["daana"]) or "<li>No specific charity strongly indicated.</li>"

    gem_rec = "".join(
        f'<li><strong>{g["planet"]} — {html.escape(g["stone"])}</strong>{" ★" if g["priority"] else ""}: '
        f'{html.escape(g["metal"])}, {html.escape(g["finger"])}, wear on {html.escape(g["day"])}. '
        f'<span class="small">{html.escape(g["reason"])}</span></li>'
        for g in r["gemstones"]["recommended"]) or "<li>No gemstone strongly indicated.</li>"

    gem_caut = "".join(
        f'<li><strong>Avoid {html.escape(g["stone"])} ({g["planet"]})</strong>: '
        f'<span class="small">{html.escape(g["reason"])}</span></li>'
        for g in r["gemstones"]["cautions"]) or "<li>None.</li>"

    notes = "".join(f"<li>{html.escape(n)}</li>" for n in r.get("notes", []))

    return f"""
    <div class="section page-break"><h2>Remedies (Upayas)</h2>
      {func_tbl}
      <h3>Mantras &amp; Worship</h3><ul>{mantra_items}</ul>
      <h3>Daana (Charity)</h3><ul>{daana_items}</ul>
      <h3>Gemstones — Recommended (functional benefics)</h3><ul>{gem_rec}</ul>
      <h3>Gemstones — Cautions (functional malefics / marakas)</h3><ul>{gem_caut}</ul>
      <h3>Notes</h3><ul>{notes}</ul>
    </div>"""


def build_report_html(
    kundali: dict, chart_style: str = "north", rectified: bool = False,
    predictions_markdown: str | None = None, remedies_markdown: str | None = None,
    varshaphal_markdown: str | None = None,
) -> str:
    style = chart_style if chart_style in ("north", "south") else "north"
    sections = [
        _cover(kundali, rectified),
        _charts(kundali, style),
        _planet_table(kundali),
        _dasha_table(kundali),
        _yogas(kundali),
        _strength(kundali),
        _ashtakavarga(kundali),
        _varshaphal(kundali),
        _varshaphal_ai(varshaphal_markdown),
        _gochar(kundali),
        _jaimini(kundali),
        _predictions(kundali, predictions_markdown),
        # The AI horoscope report carries its own functionally-filtered
        # Remedies section (7), so a separate remedies section would duplicate it.
        "" if predictions_markdown else _remedies(kundali, remedies_markdown),
    ]
    disclaimer = ('<p class="small" style="margin-top:14px;text-align:center;">'
                  'Predictions and remedies reflect classical Jyotisha tradition, offered for reflection '
                  'and cultural interest — not deterministic forecasts or professional advice.</p>')
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{_CSS}</style></head>
    <body>{''.join(sections)}{disclaimer}</body></html>"""
