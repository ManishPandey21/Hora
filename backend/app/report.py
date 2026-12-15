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
from .engine import birthzone
from .i18n import (get_lang, month, ordinal, planet as P, sign as S, t, term,
                   term_label, yoga_label)

_CSS = """
@page { size: A4; margin: 15mm 14mm; @bottom-center { content: __FOOTER__; font-size: 8px; color: #9a8a5a; } }
* { box-sizing: border-box; }
body { font-family: Georgia, 'Times New Roman', 'Noto Serif Devanagari', 'Noto Serif Telugu', 'Noto Serif Tamil', 'Noto Serif Kannada', 'Noto Serif Malayalam', 'Noto Serif Bengali', 'Noto Serif Gujarati', serif; color: #1e1b4b; font-size: 11px; line-height: 1.5; }
h1 { font-size: 26px; margin: 0 0 4px; color: #1e1b4b; }
h2 { font-size: 16px; color: #2a2560; border-bottom: 1.5px solid #c9a86a; padding-bottom: 4px; margin: 0 0 10px; }
h3 { font-size: 12.5px; color: #2a2560; margin: 10px 0 4px; }
.section { page-break-inside: avoid; margin-bottom: 16px; }
.page-break { page-break-before: always; }
.muted { color: #6b6690; }
.gold { color: #b08d3f; }
.cover { text-align: center; padding-top: 40px; }
.cover .sub { font-size: 13px; color: #6b6690; letter-spacing: 1px; text-transform: uppercase; }
.rectified-badge { display: inline-block; background: #fff3e0; color: #c25e2a; border: 1px solid #e0b088; border-radius: 10px; padding: 2px 10px; font-size: 10px; font-family: 'DejaVu Sans', 'Noto Sans Devanagari', 'Noto Sans Telugu', 'Noto Sans Tamil', 'Noto Sans Kannada', 'Noto Sans Malayalam', 'Noto Sans Bengali', 'Noto Sans Gujarati', sans-serif; }
.profile { margin: 24px auto 0; width: 70%; border-collapse: collapse; }
.profile td { padding: 7px 10px; border-bottom: 1px solid #ecdfbf; font-size: 12px; }
.profile td:first-child { color: #6b6690; width: 40%; text-transform: uppercase; font-size: 9.5px; letter-spacing: .5px; font-family: 'DejaVu Sans', 'Noto Sans Devanagari', 'Noto Sans Telugu', 'Noto Sans Tamil', 'Noto Sans Kannada', 'Noto Sans Malayalam', 'Noto Sans Bengali', 'Noto Sans Gujarati', sans-serif; }
table.data { width: 100%; border-collapse: collapse; font-family: 'DejaVu Sans', 'Noto Sans Devanagari', 'Noto Sans Telugu', 'Noto Sans Tamil', 'Noto Sans Kannada', 'Noto Sans Malayalam', 'Noto Sans Bengali', 'Noto Sans Gujarati', sans-serif; font-size: 9.5px; }
table.data th { text-align: left; color: #6b6690; text-transform: uppercase; font-size: 8.5px; letter-spacing: .4px; border-bottom: 1px solid #c9a86a; padding: 4px 5px; }
table.data td { padding: 4px 5px; border-bottom: 1px solid #f0e8d2; }
table.data.md { margin: 6px 0 10px; page-break-inside: auto; }
table.data.md td { vertical-align: top; }
table.data.md tr { page-break-inside: avoid; }
h2.md { font-size: 14.5px; color: #2a2560; margin: 16px 0 5px; padding-bottom: 3px; border-bottom: 1px solid #e3d3a8; page-break-after: avoid; }
h3.md { page-break-after: avoid; }
h4.md { font-size: 11.5px; color: #2a2560; margin: 8px 0 3px; font-family: 'DejaVu Sans', 'Noto Sans Devanagari', 'Noto Sans Telugu', 'Noto Sans Tamil', 'Noto Sans Kannada', 'Noto Sans Malayalam', 'Noto Sans Bengali', 'Noto Sans Gujarati', sans-serif; page-break-after: avoid; }
blockquote { margin: 6px 0; padding-left: 9px; border-left: 2px solid #c9a86a; color: #4a4570; font-style: italic; }
li.nested { margin-left: 16px; list-style-type: circle; }
hr { border: 0; border-top: 1px solid #e3d3a8; margin: 10px 0; }
svg text { font-family: 'DejaVu Sans', 'Noto Sans Devanagari', 'Noto Sans Telugu', 'Noto Sans Tamil', 'Noto Sans Kannada', 'Noto Sans Malayalam', 'Noto Sans Bengali', 'Noto Sans Gujarati', sans-serif; }
code { font-family: monospace; font-size: .9em; background: #f7f0de; padding: 0 2px; }
.charts { display: flex; flex-wrap: wrap; gap: 10px; justify-content: center; }
.chart { width: 31%; text-align: center; margin-bottom: 8px; page-break-inside: avoid; }
.chart svg { width: 190px; height: 190px; }
.card { border: 1px solid #e3d6b3; border-radius: 8px; padding: 9px 12px; margin-bottom: 8px; page-break-inside: avoid; }
.chip { display: inline-block; border-radius: 10px; padding: 1px 7px; font-size: 8.5px; font-family: 'DejaVu Sans', 'Noto Sans Devanagari', 'Noto Sans Telugu', 'Noto Sans Tamil', 'Noto Sans Kannada', 'Noto Sans Malayalam', 'Noto Sans Bengali', 'Noto Sans Gujarati', sans-serif; border: 1px solid #ccc; margin-right: 3px; }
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


def L(key: str, **params) -> str:
    """PDF copy from the message catalogue (``pdf.*``)."""
    return t("pdf." + key, **params)


def _P(name: str) -> str:
    """Standalone planet name: native (English) outside English."""
    return term_label("planet", name)


def _S(name: str) -> str:
    return term_label("sign", name)


def _N(name: str) -> str:
    return term_label("nakshatra", name)


def _lab(x: str) -> str:
    return term("label", x)


def _date(d: datetime, with_time: bool = False, long_month: bool = False) -> str:
    if get_lang() == "en":
        fmt = "%d %B %Y" if long_month else "%d %b %Y"
        return d.strftime(fmt + (", %H:%M:%S" if with_time else ""))
    out = f"{d.day:02d} {month(d.month)} {d.year}"
    return out + (d.strftime(", %H:%M:%S") if with_time else "")


def _fmt_local(s: str) -> str:
    """A birth-place wall-clock time from the engine ("YYYY-MM-DD HH:MM:SS") as a readable date and time."""
    try:
        return _date(datetime.fromisoformat(s), with_time=True)
    except Exception:
        return s


def _fmt_date(iso: str) -> str:
    """A date for the reader: an instant ("…T…Z") on the birth place's calendar,
    a plain date as it is."""
    try:
        return _date(datetime.fromisoformat(birthzone.day(iso)))
    except Exception:
        return iso


def _flag(f: str) -> str:
    """Narayana flag such as 'A10 in sign' / 'UL aspected'."""
    for suffix in (" in sign", " aspected"):
        if f.endswith(suffix):
            return f"{f[:-len(suffix)]} {_lab(suffix.strip())}"
    return f


# ------------------------------- sections ----------------------------------- #
def _cover(k: dict, rectified: bool) -> str:
    m = k["meta"]
    tob = ""
    try:
        birth = datetime.fromisoformat(m["birth_utc"].replace("Z", ""))
        from datetime import timedelta
        local = birth + timedelta(hours=m["tz_offset_hours"])
        tob = _date(local, with_time=True, long_month=True)
    except Exception:
        tob = m["birth_utc"]
    badge = f'<div class="rectified-badge">{L("rectified_badge")}</div>' if rectified else ""
    lg = k["lagna"]
    rows = [
        (L("cover.name"), html.escape(m.get("name") or "—")),
        (L("cover.dob"), f"{tob} {L('cover.local')} {badge}"),
        (L("cover.place"), html.escape(m.get("place") or "—")),
        (L("cover.coords"), f"{m['latitude']:.4f}, {m['longitude']:.4f}"),
        (L("cover.ayanamsa"), f"{m['ayanamsa']} ({m['ayanamsa_value']}&deg;)"),
        (L("cover.lagna"), f"{_S(lg['sign'])} {lg['dms']} &middot; {_N(lg['nakshatra'])} {L('pada')} {lg['pada']}"),
        (L("cover.system"), f"{m['house_system']} &middot; {L('node_true' if m['node_type']=='true' else 'node_mean')}"),
    ]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in rows)
    return f"""
    <div class="cover">
      <div class="sub">{L("cover.sub")}</div>
      <h1>{html.escape(m.get('name') or L('cover.default_title'))}</h1>
      <table class="profile">{tr}</table>
      <p class="small" style="margin-top:28px;">{L("cover.computed", date=_date(datetime.utcnow()))}</p>
    </div>"""


def _charts(k: dict, style: str) -> str:
    charts = []
    charts.append(svg_charts.chart_svg(style, k["lagna"]["sign_index"], svg_charts.d1_placements(k), L("chart.D1")))
    # Every divisional chart the engine computed, as on screen (D2, D4, D7, D9, D10, D24 by default).
    extra = sorted((v for v in (k.get("vargas") or {}) if v != "D1"), key=lambda v: int(v[1:]))
    for v in extra:
        title = f'{v} · {term("varga", k["vargas"][v].get("name", v))}'
        charts.append(svg_charts.chart_svg(style, k["vargas"][v]["lagna_sign"], svg_charts.varga_placements(k, v), title))
    return f'<div class="section page-break"><h2>{L("charts")}</h2><div class="charts">{"".join(charts)}</div></div>'


def _th(*keys: str) -> str:
    return "".join(f"<th>{L('th.' + k)}</th>" for k in keys)


def _planet_table(k: dict) -> str:
    rows = []
    for p in k["planets"]:
        dig = (p.get("dignity") or {}).get("status", "—")
        state = []
        if p.get("retrograde") and p["name"] != "Ascendant":
            state.append(L("retro_abbr"))
        if p.get("combust"):
            state.append(L("combust"))
        rows.append(
            f"<tr><td>{_P(p['name'])}</td><td>{_S(p['sign'])}</td><td>{p['dms']}</td>"
            f"<td>{1 if p['name']=='Ascendant' else p['house']}</td><td>{_N(p['nakshatra'])}</td>"
            f"<td>{p['pada']}</td><td>{term_label('dignity', dig)}</td><td>{', '.join(state) or '—'}</td></tr>"
        )
    return f"""
    <div class="section"><h2>{L("positions")}</h2>
    <table class="data"><thead><tr>
    {_th("planet", "sign", "degree", "house", "nakshatra", "pada", "dignity", "state")}
    </tr></thead><tbody>{''.join(rows)}</tbody></table></div>"""


def _dasha_table(k: dict) -> str:
    rows = []
    for md in k["dasha"]["mahadashas"]:
        act = " &#9733;" if md.get("active") else ""
        rows.append(
            f'<tr><td colspan="4" style="padding-top:7px;"><strong>{L("dasha.md", lord=_P(md["lord"]))}</strong>{act} '
            f'<span class="muted">{_fmt_date(md["start"])} – {_fmt_date(md["end"])}</span></td></tr>'
        )
        for ad in md.get("antardashas", []):
            aact = " &#9733;" if ad.get("active") else ""
            rows.append(
                f'<tr><td style="padding-left:16px;">{P(md["lord"])} / {P(ad["lord"])}{aact}</td>'
                f'<td>{_fmt_date(ad["start"])}</td><td>{_fmt_date(ad["end"])}</td>'
                f'<td>{L("yr", n=format(ad["years"], ".2f"))}</td></tr>'
            )
    d = k["dasha"]
    return f"""
    <div class="section page-break"><h2>{L("dasha.title")}</h2>
    <p class="small">{L("dasha.note", lord=P(d['start_lord']), bal=format(d['balance_years'], '.2f'), nak=term('nakshatra', d['moon_nakshatra']))}</p>
    <table class="data"><tbody>{''.join(rows)}</tbody></table></div>"""


def _more_dashas(k: dict, systems: tuple[str, ...] = ("yogini", "ashtottari", "chara", "kalachakra")) -> str:
    ds = k.get("dashas")
    if not ds:
        return ""

    def name(kind: str, lord: str) -> str:
        if kind == "yogini":
            return html.escape(term_label("yogini", lord))
        return html.escape(_S(lord) if kind == "sign" else _P(lord))

    def short(kind: str, lord: str) -> str:
        return html.escape(term({"yogini": "yogini", "sign": "sign"}.get(kind, "planet"), lord))

    def _e(x) -> str:
        return html.escape(str(x))

    blocks = []
    for key in systems:
        d = ds.get(key)
        if not d:
            continue
        kind = d["kind"]
        if key == "yogini":
            first = d["mahadashas"][0]
            note = L("dashas.yogini.note", yogini=_e(term("yogini", d["start_lord"])), planet=_e(P(first["planet"])),
                     bal=format(d["balance_years"], ".2f"), nak=_e(term("nakshatra", d["moon_nakshatra"])))
        elif key == "ashtottari":
            ap = d["applicability"]
            note = L("dashas.ashtottari.note", lord=_e(P(d["start_lord"])), bal=format(d["balance_years"], ".2f"))
            note += " " + (L("dashas.ashtottari.met", house=ordinal(ap["rahu_house_from_lagna_lord"]))
                           if ap["met"] else L("dashas.ashtottari.unmet"))
        elif key == "kalachakra":
            note = L("dashas.kalachakra.note", nak=_e(term("nakshatra", d["moon_nakshatra"])), pada=d["moon_pada"],
                     group=_e(term("kalachakra", d["group"].capitalize())), years=d["paramayus"],
                     deha=_e(term("sign", d["deha"])), jeeva=_e(term("sign", d["jeeva"])),
                     sign=_e(term("sign", d["start_lord"])), bal=format(d["balance_years"], ".2f"))
            note += " " + L("dashas.kalachakra.gati")
        else:
            note = L("dashas.chara.note", sign=_e(term("sign", d["start_lord"])),
                     direction=L("dashas." + d["direction"])) + " " + L("dashas.chara.colord")
        act = d["active"]
        path = " › ".join(short(kind, x) for x in (act["mahadasha"], act["antardasha"]) if x)
        rows = []
        for md in d["mahadashas"]:
            star = " &#9733;" if md["active"] else ""
            extra = f" · {_e(P(md['planet']))}" if kind == "yogini" else ""
            if md.get("cycle") == 2:
                extra += f' <span class="muted">({L("dashas.cycle2")})</span>'
            if md.get("gati"):
                extra += f' <span class="muted">({_e(term("kalachakra", md["gati"]))})</span>'
            rows.append(f'<tr><td>{name(kind, md["lord"])}{extra}{star}</td><td>{_e(_fmt_date(md["start"]))}</td>'
                        f'<td>{_e(_fmt_date(md["end"]))}</td><td>{_e(format(md["years"], "g"))}</td></tr>')
        title = L("dashas.system", system=_e(term("dasha_system", d["system"])))
        blocks.append(
            f'<h3>{title}</h3><p class="small">{note}</p>'
            + (f'<p class="small"><strong>{L("dashas.running", path=path)}</strong></p>' if path else "")
            + f'<table class="data"><thead><tr>{_th("mahadasha", "from", "to", "years")}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')
    if not blocks:
        return ""
    return f'<div class="section page-break"><h2>{L("dashas.title")}</h2>{"".join(blocks)}</div>'


def _yoga_card(y: dict, dosha: bool = False) -> str:
    def chip(p: str) -> str:
        roles = y.get("badges", {}).get(p, [])
        cls = "yk" if "Yogakaraka" in roles else "ben" if "Functional Benefic" in roles else \
            "mal" if "Functional Malefic" in roles else ""
        tip = f' ({", ".join(term("badge", r) for r in roles)})' if roles else ""
        return f'<span class="chip {cls}">{html.escape(P(p) + tip)}</span>'
    chips = "".join(chip(p) for p in y["planets"])
    meta = []
    if y.get("band"):
        meta.append(L("band_line", label=L("intensity" if dosha else "strength"),
                      band=term_label("band", y["band"]), score=y["score"]))
    if y.get("active"):
        meta.append(L("active_running", levels=html.escape(", ".join(y.get("active_levels", [])))))
    elif y.get("season"):
        s = y["season"]
        note = "" if s.get("pair") else L("one_planet_note")
        meta.append(L("peaks_in" if dosha else "activates_in", md=html.escape(P(s["md"])),
                      ad=html.escape(P(s["ad"])), frm=_fmt_date(s["from"]), to=_fmt_date(s["to"])) + note)
    if y.get("reasons"):
        label = L("caveats") if y.get("band") == "Full" else L("softened_by")
        meta.append(f"{label}: " + html.escape("; ".join(y["reasons"])))
    if y.get("cancel_reasons"):
        meta.append(f'{L("cancelled_by")}: ' + html.escape("; ".join(y["cancel_reasons"])))
    if y.get("cancel_rule_note"):
        meta.append(html.escape(y["cancel_rule_note"]))
    lines = "".join(f'<div style="margin-top:2px;">{m}</div>' for m in meta)
    return (f'<div class="card"><strong>{html.escape(yoga_label(y["name"]))}</strong> {chips}{lines}'
            f'<div style="margin-top:3px;color:#555;">{html.escape(y["basis"])}</div></div>')


def _yogas(k: dict) -> str:
    title = L("yogas.title")
    a = k.get("yoga_assessment")
    if not a:
        cards = [_yoga_card(y) for y in k["yogas"] if y.get("present")]
        body = "".join(cards) or f'<p>{L("yogas.none")}</p>'
        return f'<div class="section page-break"><h2>{title}</h2>{body}</div>'
    groups = [("Active Now", a["yogas"]["active_now"]),
              ("Strong — Awaiting Season", a["yogas"]["strong_awaiting"]),
              ("Softened — Awaiting Season", a["yogas"]["softened_awaiting"])]
    parts = []
    for gtitle, items in groups:
        if items:
            parts.append(f'<h3>{html.escape(_lab(gtitle))} ({len(items)})</h3>' + "".join(_yoga_card(y) for y in items))
    if not parts:
        parts.append(f'<p>{L("yogas.none")}</p>')
    parts.append(f'<h3>{L("doshas.title")}</h3>')
    if a["doshas"]["to_note"]:
        parts.append("".join(_yoga_card(y, dosha=True) for y in a["doshas"]["to_note"]))
    else:
        parts.append(f'<p><strong>{L("doshas.none")}</strong></p>')
    if a["doshas"]["cancelled"]:
        parts.append(f'<h3>{L("doshas.cancelled", n=len(a["doshas"]["cancelled"]))}</h3>'
                     + "".join(_yoga_card(y, dosha=True) for y in a["doshas"]["cancelled"]))
    absent = [y for y in k["yogas"] if not y.get("present")]
    if absent:
        items = "".join(f'<li><strong>{html.escape(yoga_label(y["name"]))}:</strong> {html.escape(y["basis"])}</li>'
                        for y in absent)
        parts.append(f'<h3>{L("yogas.absent")}</h3><ul>{items}</ul>')
    bl = a.get("baadhaka")
    rules = L("yogas.rules")
    if bl:
        rules += L("yogas.baadhaka", planet=html.escape(P(str(bl))))
    parts.append(f'<p style="font-size:8.5px;color:#666;">{rules}</p>')
    return f'<div class="section page-break"><h2>{title}</h2>{"".join(parts)}</div>'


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
            f"<tr><td>{_P(p)}</td><td>{v['total_virupas']:.2f}</td><td><strong>{v['rupas']:.2f}</strong></td>"
            f"<td>{v['required_rupas']:.2f}</td>"
            f"<td style=\"color:{'#2f7d4f' if ok else '#b4532a'};font-weight:600\">{v['strength_pct']:.1f}%</td>"
            f"<td>{v['ishta_phala']:.2f}</td><td>{v['kashta_phala']:.2f}</td><td>{v['rank']}</td></tr>")
    main = (f'<table class="data"><thead><tr>{_th("planet", "shadbala", "in_rupas", "required", "pct_strength", "ishta", "kashta", "rank")}'
            f'</tr></thead><tbody>{"".join(rows)}</tbody></table>')
    crow = []
    for p in _SEVEN:
        v = sb["planets"][p]
        cells = "".join(f"<td>{v[c]:.2f}</td>" for c in
                        ("sthana", "dig", "kala", "chesta", "naisargika", "drik", "total_virupas"))
        crow.append(f"<tr><td>{_P(p)}</td>{cells}</tr>")
    comp = (f'<h3>{L("sb.components")}</h3><table class="data"><thead><tr>'
            f'{_th("planet", "sthana", "dig", "kala", "chesta", "naisargika", "drik", "total")}'
            f'</tr></thead><tbody>{"".join(crow)}</tbody></table>')
    ctx = sb["context"]
    note = (f'<p class="small">' + L(
        "sb.context", by=L("day" if ctx["birth_by_day"] else "night"), vara=P(ctx["vara_lord"]),
        hora=P(ctx["hora_lord"]), tribhaga=P(ctx["tribhaga_lord"]), abda=P(ctx["abda_lord"]),
        masa=P(ctx["masa_lord"])) + '</p>')
    brow = "".join(
        f"<tr><td>{L('bb.house', ord=ordinal(r['house']), sign=html.escape(S(r['madhya_sign'])), lord=P(r['lord']))}</td>"
        f"<td>{r['total_virupas']:.2f}</td><td><strong>{r['rupas']:.2f}</strong></td>"
        f"<td>{r['lord_bala']:.2f}</td><td>{r['dig_bala']:.2f}</td><td>{r['drishti_bala']:.2f}</td>"
        f"<td>{r['rank']}</td></tr>" for r in bb["houses"])
    bhava = (f'<h3>{L("bb.title")}</h3><table class="data"><thead><tr>'
             f'{_th("house", "bhava_bala", "in_rupas", "lord_bala", "dig_bala", "drig_bala", "rank")}'
             f'</tr></thead><tbody>{brow}</tbody></table>'
             f'<p class="small">{L("bb.note", method=html.escape(bb["bhava_madhya_method"]))}</p>')
    return (f'<div class="section page-break"><h2>{L("sb.title")}</h2>'
            f'<h3>{L("sb.subtitle")}</h3>{main}{note}{comp}{bhava}</div>')


_SIGN_ABBR = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"]
_SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
          "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]


def _sign_abbr(i: int) -> str:
    return _SIGN_ABBR[i] if get_lang() == "en" else S(_SIGNS[i])


def _ashtakavarga(k: dict) -> str:
    av = k.get("ashtakavarga")
    if not av:
        return ""
    lag = av["lagna_sign"]
    head = "".join(f"<th>{h + 1}<br><span class=\"small\">{_sign_abbr((lag + h) % 12)}</span></th>"
                   for h in range(12))

    def cell(n: int, sav: bool = False) -> str:
        hi, lo = (28, 25) if sav else (5, 3)
        style = ("color:#2f7d4f;font-weight:600" if n >= hi else
                 "color:#b4532a;font-weight:600" if n < lo else "")
        return f'<td style="{style}">{n}</td>'

    rows = "".join(
        f"<tr><td>{_P(p)}</td>{''.join(cell(n) for n in av['bav'][p]['by_house'])}"
        f"<td><strong>{av['bav'][p]['total']}</strong></td></tr>" for p in _SEVEN)
    lb = av.get("lagna_bav")
    lagna = (f"<tr><td><em>{html.escape(term_label('term', 'Lagna'))}</em></td>{''.join(cell(n) for n in lb['by_house'])}"
             f"<td><strong>{lb['total']}</strong></td></tr>") if lb else ""
    sav = (f"<tr><td><strong>{L('sav')}</strong></td>{''.join(cell(n, True) for n in av['sav']['by_house'])}"
           f"<td><strong>{av['sav']['total']}</strong></td></tr>")
    grid = (f'<table class="data"><thead><tr>{_th("planet")}{head}{_th("total")}</tr></thead>'
            f'<tbody>{rows}{lagna}{sav}</tbody></table>'
            f'<p class="small">{L("av.note")}</p>'
            + (f'<p class="small">{L("av.lagna_note")}</p>' if lb else ""))
    reduced = ""
    if "ekadhipatya_by_house" in av["sav"]:
        rrows = "".join(
            f"<tr><td>{L(label)}</td>{''.join(f'<td>{n}</td>' for n in av['sav'][key + '_by_house'])}"
            f"<td><strong>{av['sav'][key + '_total']}</strong></td></tr>"
            for key, label in (("trikona", "av.trikona_row"), ("ekadhipatya", "av.ekadhipatya_row")))
        reduced = (f'<h3>{L("av.reduced")}</h3><table class="data"><thead><tr><th></th>{head}{_th("total")}'
                   f'</tr></thead><tbody>{rrows}</tbody></table><p class="small">{L("av.reduced_note")}</p>')
    prow = "".join(
        f"<tr><td>{_P(p)}</td><td>{v['total']}</td><td>{v['bindus_in_own_sign']}</td><td>{v['rasi_pinda']}</td>"
        f"<td>{v['graha_pinda']}</td><td><strong>{v['shodhya_pinda']}</strong></td></tr>"
        for p, v in ((p, av["bav"][p]) for p in _SEVEN))
    pinda = (f'<h3>{L("av.pinda")}</h3><table class="data"><thead><tr>'
             f'{_th("planet", "bav_total", "bindus_placed", "rasi_pinda", "graha_pinda", "shodhya_pinda")}'
             f'</tr></thead><tbody>{prow}</tbody></table>'
             f'<p class="small">{L("av.pinda_note")}</p>')
    return (f'<div class="section page-break"><h2>{L("av.title")}</h2>'
            f'<h3>{L("av.subtitle")}</h3>{grid}{reduced}{_av_reading(av.get("analysis"))}{pinda}</div>')


_GRADE_COLOR = {"favourable": "#2f7d4f", "strong": "#2f7d4f", "weak": "#b4532a"}


def _av_reading(a: dict | None) -> str:
    """The engine's pre-judged Ashtakavarga reading: house lists, Purushartha totals,
    the 11th/10th/12th checks and each planet's own BAV grade (values only)."""
    if not a:
        return ""
    hs = lambda xs: ", ".join(str(int(x)) for x in xs) or "—"
    grade = lambda g: (f'<span style="color:{_GRADE_COLOR.get(g, "inherit")}">'
                       f'{_e(term("label", g).capitalize() if get_lang() == "en" else term("label", g))}</span>')
    aims = {w: next((v for k, v in a["purushartha"].items() if k.startswith(w)), "—")
            for w in ("Dharma", "Artha", "Kama", "Moksha")}
    ck = a["checks"]
    tick = lambda b: '<span style="color:#2f7d4f">✓</span>' if b else '<span style="color:#b4532a">✗</span>'
    lists = (f'<p><strong>{L("av.strongest")}:</strong> {hs(a["strongest_houses"])} · '
             f'<strong>{L("av.weakest")}:</strong> {hs(a["weakest_houses"])}<br>'
             f'<strong>{L("av.favourable")}:</strong> {hs(a["favourable_houses"])} · '
             f'<strong>{L("av.weak_list")}:</strong> {hs(a["weak_houses"])}</p>')
    aim_row = "".join(f'<td>{L("av." + w.lower())}: <strong>{aims[w]}</strong></td>' for w in aims)
    checks = " · ".join(
        f'{L("av.exceeds", a=x, b=y)} {tick(ck.get(key))}'
        for x, y, key in ((11, 10, "11th_exceeds_10th"), (10, 12, "10th_exceeds_12th"), (1, 12, "1st_exceeds_12th")))
    totals = " · ".join(f'{L("av." + n)}: <strong>{ck[n + "_total"]}</strong>' for n in ("kendra", "trikona", "dusthana"))
    prow = "".join(
        f'<tr><td>{_P(p)}</td><td>{v["house"]}</td><td>{v["bindus_in_own_sign"]}</td>'
        f'<td>{grade(v["grade"])}</td><td>{v["sav_of_house"]}</td></tr>'
        for p, v in a["planets"].items())
    return (f'<h3>{L("av.read")}</h3><p class="small">{L("av.read_note")}</p>{lists}'
            f'<p><strong>{L("av.purushartha")}</strong></p><table class="data"><tbody><tr>{aim_row}</tr></tbody></table>'
            f'<p><strong>{L("av.checks")}:</strong> {checks}<br>{totals}</p>'
            f'<table class="data"><thead><tr>{_th("planet", "house")}<th>{L("av.col_own")}</th>'
            f'<th>{L("av.col_grade")}</th><th>{L("av.col_sav")}</th></tr></thead><tbody>{prow}</tbody></table>')


def _varshaphal(k: dict) -> str:
    v = k.get("varshaphal")
    if not v:
        return ""
    vl, mu = v["varsha_lagna"], v["muntha"]
    facts = [
        (L("vp.year"), L("vp.year_val", n=v['year_number'], done=v['completed_years'])),
        (L("vp.pravesh"), L("vp.pravesh_val", at=_fmt_local(v['pravesh_local']), day=term("weekday", v['weekday']),
                            dn=L("day" if v['day_birth'] else "night"), next=_fmt_local(v['next_pravesh_local']))),
        (L("vp.lagna"), L("vp.lagna_val", sign=_S(vl['sign']), deg=format(vl['degree'], ".2f"),
                          nak=term("nakshatra", vl['nakshatra']), lord=P(vl['lord']))),
        (L("vp.muntha"), L("vp.muntha_val", sign=_S(mu['sign']), house=mu['house'],
                           fav=_lab('favourable' if mu['favourable_house'] else 'unfavourable'),
                           lord=P(mu['lord']), lh=mu['lord_house'])),
        (L("vp.varsheshwara"), f"<strong>{_P(v['varsheshwara'])}</strong> &mdash; {html.escape(v['varsheshwara_basis'])}"),
    ]
    facts_html = "".join(f"<tr><th style=\"text-align:left;width:30%\">{a}</th><td>{b}</td></tr>" for a, b in facts)
    prow = "".join(
        f"<tr><td>{_P(p['name'])}</td><td>{_S(p['sign'])}</td><td>{p['degree']:.2f}&deg;</td><td>{p['house']}</td>"
        f"<td>{term('nakshatra', p['nakshatra'])}-{p['pada']}</td><td>{html.escape(term_label('dignity', p['dignity']['status']))}</td>"
        f"<td>{L('retro_abbr') if p['retrograde'] else ''}{' ' + L('combust_abbr') if p['combust'] else ''}</td></tr>"
        for p in v["planets"])
    planets = (f'<h3>{L("vp.chart")}</h3><table class="data"><thead><tr>'
               f'{_th("planet", "sign", "degree", "house", "nakshatra", "dignity", "flags")}</tr></thead>'
               f'<tbody>{prow}</tbody></table>')
    off = "".join(f"<tr><td>{term_label('office', o)}</td><td>{_P(p)}</td></tr>" for o, p in v["panchadhikaris"].items())
    crow = "".join(
        f"<tr><td>{_P(c['planet'])}</td><td>{', '.join(term('office', o) for o in c['offices'])}</td><td>{c['house_in_varsha']}</td>"
        f"<td>{_lab(c['aspect_to_lagna'] or 'none')}</td><td>{c['pancha_vargiya_bala']:.2f}</td></tr>" for c in v["candidates"])
    offices = (f'<h3>{L("vp.offices")}</h3><table class="data"><thead><tr>{_th("office", "planet")}'
               f'</tr></thead><tbody>{off}</tbody></table>'
               f'<table class="data"><thead><tr>{_th("candidate", "offices", "house", "tajika_aspect", "pvb")}'
               f'</tr></thead><tbody>{crow}</tbody></table>')
    brow = "".join(
        f"<tr><td>{_P(n)}</td>" + "".join(f"<td>{b[c]:.2f}</td>" for c in ("kshetra", "uchcha", "hadda", "drekkana", "navamsha"))
        + f"<td>{b['total']:.2f}</td><td><strong>{b['bala']:.2f}</strong></td><td>{term_label('bala_class', b['class'])}</td></tr>"
        for n, b in v["pancha_vargiya_bala"].items())
    bala = (f'<h3>{L("vp.pvb")}</h3><table class="data"><thead><tr>'
            f'{_th("planet", "kshetra", "uchcha", "hadda", "drekkana", "navamsha", "total", "bala4", "class")}</tr></thead>'
            f'<tbody>{brow}</tbody></table>')
    mrow = "".join(
        f"<tr{' style=\"background:#fbf3dc\"' if m['current'] else ''}><td>{_P(m['lord'])}</td><td>{_fmt_date(m['start'])}</td>"
        f"<td>{_fmt_date(m['end'])}</td><td>{m['days']:.1f}</td></tr>" for m in v["mudda_dasha"])
    mudda = (f'<h3>{L("vp.mudda")}</h3><table class="data"><thead><tr>{_th("lord", "from", "to", "days")}'
             f'</tr></thead><tbody>{mrow}</tbody></table>'
             f'<p class="small">{html.escape(v["conventions"])} {L("vp.tajika_note")}</p>')
    return (f'<div class="section page-break"><h2>{L("vp.title")}</h2>'
            f'<table class="data">{facts_html}</table>{planets}{offices}{bala}{mudda}</div>')


_VERDICT_COLOR = {"good": "#2f7d4f", "mildly good": "#2f7d4f", "mitigated": "#8a6d1f",
                  "mixed": "#8a6d1f", "difficult": "#b4532a"}


def _gochar(k: dict) -> str:
    g = k.get("gochar")
    if not g:
        return ""
    rows = []
    for p in g["planets"]:
        bav = "&ndash;" if p["bav_bindus"] is None else f"{p['bav_bindus']} ({_lab(p['bav_grade'])})"
        kak = ("&ndash;" if p.get("kakshya_lord") is None else
               f"{P(p['kakshya_lord'])} {'&#10003;' if p['kakshya_bindu'] else '&#10007;'}")
        vedha = L("gc.vedha_by", planets=", ".join(P(x) for x in p['vedha_by'])) if p["vedha_by"] else ""
        col = _VERDICT_COLOR.get(p["verdict"], "")
        rows.append(
            f"<tr><td>{_P(p['planet'])}</td><td>{S(p['sign'])} {p['degree']:.2f}&deg;{' ' + L('retro_abbr') if p['retrograde'] else ''}</td>"
            f"<td>{p['house_from_moon']}</td><td>{p['house_from_lagna']}</td>"
            f"<td>{html.escape(_lab(p['classical']))}{html.escape(vedha)}</td><td>{bav}</td><td>{p['sav']}</td>"
            f"<td>{kak}</td><td style=\"color:{col};font-weight:600\">{_lab(p['verdict'])}</td></tr>")
    ref = g["reference"]
    table = (f'<table class="data"><thead><tr>'
             f'{_th("planet", "transit", "from_moon", "from_lagna", "classical_vedha", "own_bav", "sav", "kakshya", "verdict")}</tr></thead>'
             f'<tbody>{"".join(rows)}</tbody></table>'
             f'<p class="small">{L("gc.note", asof=_fmt_date(g["as_of"]), moon=S(ref["moon_sign"]), lagna=S(ref["lagna_sign"]))}</p>')
    sat = g["saturn"]

    def spans(ws: list[dict]) -> str:
        return ", ".join(L("gc.span", frm=_fmt_date(w['from']) if w['from'] else L('gc.before_birth'),
                                to=_fmt_date(w['to']) if w['to'] else L('gc.later'))
                         + (f" <strong>{L('gc.now')}</strong>" if w["current"] else "") for w in ws) or _lab("none")
    sade_rows = "".join(
        f"<tr><td>{_fmt_date(w['from']) if w['from'] else '&ndash;'}</td><td>{_fmt_date(w['to']) if w['to'] else '&ndash;'}</td><td>"
        + "; ".join(f"{_lab(ph['phase'])}: " + L("gc.span", frm=_fmt_date(ph['from']), to=_fmt_date(ph['to'])) for ph in w["phases"])
        + f"</td><td>{L('gc.now_plain') if w['current'] else ''}</td></tr>" for w in sat["sade_sati"])
    saturn = (f'<h3>{L("gc.saturn")}</h3><p>'
              + L("gc.status", status=_lab(sat["status"]), house=sat["house_from_moon"]) + '</p>'
              f'<table class="data"><thead><tr>{_th("sade_from", "to", "phases")}<th></th></tr></thead>'
              f'<tbody>{sade_rows}</tbody></table>'
              f'<p class="small">{_lab("Kantaka (Ardhashtama) Shani")}: {spans(sat["kantaka_shani"])}. '
              f'{_lab("Ashtama Shani")}: {spans(sat["ashtama_shani"])}.</p>')
    up = "".join(
        f"<tr><td>{_fmt_date(u['date'])}</td><td>{_P(u['planet'])}</td><td>{_S(u['sign'])}</td><td>{u['house_from_moon']}</td>"
        f"<td>{_lab('favourable' if u['favourable_house'] else 'unfavourable')}</td>"
        f"<td>{u.get('bav_bindus', '&ndash;')}</td><td>{u['sav']}</td></tr>" for u in g["upcoming_ingresses"])
    upcoming = (f'<h3>{L("gc.upcoming")}</h3><table class="data"><thead><tr>'
                f'{_th("date", "planet", "enters", "from_moon", "gochar", "own_bav", "sav")}'
                f'</tr></thead><tbody>{up}</tbody></table>')
    dbl = ", ".join(str(h) for h in g["double_transit_houses"]) or _lab("none")
    return (f'<div class="section page-break"><h2>{L("gc.title")}</h2>{table}'
            f'<p>{L("gc.double", houses=dbl)}</p>'
            f'{saturn}{upcoming}<p class="small">{html.escape(g["conventions"])}</p></div>')


_NOW = ' style="background:#fbf3dc;font-weight:600"'


def _jaimini(k: dict) -> str:
    j = k.get("jaimini")
    if not j:
        return ""
    esc = html.escape
    now = f" {L('gc.now')}"

    def names(ps: list[str], empty_key: str) -> str:
        return ", ".join(P(p) for p in ps) or L(empty_key)
    krow = "".join(
        f"<tr><td><strong>{c['symbol']}</strong> {term_label('karaka', c['karaka'])}</td><td>{_P(c['planet'])}</td>"
        f"<td>{c['advancement']:.2f}&deg;</td><td>{esc(c['signifies'])}</td></tr>" for c in j["chara_karakas"])
    km = j["karakamsa"]
    karakas = (f'<h3>{L("jm.karakas")}</h3><table class="data"><thead><tr>'
               f'{_th("karaka", "planet", "advancement", "signifies")}</tr></thead><tbody>{krow}</tbody></table>'
               '<p class="small">' + L(
                   "jm.karakamsa", ak=P(km["atmakaraka"]), sign=S(km["sign"]), house=km["house_in_d9"],
                   occ=names(km["d9_occupants"], "jm.none"), twelfth=S(km["twelfth_from_karakamsa"]),
                   occ12=names(km["twelfth_occupants"], "jm.empty")) + '</p>')

    ap = j["arudha_padas"]
    charts = list(ap)
    arow = "".join(
        f"<tr><td><strong>{key}</strong> <span class=\"small\">{esc(ap['D1'][key]['signifies'])}</span></td>"
        + "".join(f"<td>{S(ap[c][key]['sign'])} ({ap[c][key]['house']})</td>" for c in charts) + "</tr>"
        for key in ap["D1"])
    al = ap["D1"]["AL"]
    gains = "; ".join(f"{h}: {names(ps, 'jm.empty')}" for h, ps in al.get("houses_from_al", {}).items())
    arudhas = (f'<h3>{L("jm.arudhas")}</h3><table class="data"><thead><tr>{_th("pada")}'
               + "".join(f"<th>{c}</th>" for c in charts)
               + f'</tr></thead><tbody>{arow}</tbody></table>'
               f'<p class="small">{L("jm.arudha_note", occ=names(al.get("occupants", []), "jm.no_planet"), gains=gains)}</p>')

    sl = j["special_lagnas"]
    lrow = "".join(
        f"<tr><td><strong>{key}</strong></td><td>{S(sl[key]['sign'])} {sl[key]['degree']:.2f}&deg;</td>"
        f"<td>{sl[key]['house']}</td><td>{esc(sl[key]['signifies'])}</td></tr>" for key in ("HL", "GL", "SL"))
    y = j["yogada"]

    def ylist(rows: list[dict]) -> str:
        return "".join(f"<li><strong>{_P(r['planet'])}</strong>: {esc(r['basis'])}</li>" for r in rows) or f"<li>{L('jm.none_item')}</li>"
    notes = "".join(f'<p class="small">{esc(y[n])}</p>' for n in ("wealth_HL_note", "power_GL_note") if y.get(n))
    lagnas = (f'<h3>{L("jm.lagnas")}</h3><table class="data"><thead><tr>{_th("lagna", "position", "house", "signifies")}'
              f'</tr></thead><tbody>{lrow}</tbody></table>'
              '<p class="small">' + L(
                  "jm.sunrise", at=_fmt_local(sl["sunrise_local"]), sun=format(sl["sun_at_sunrise"], ".2f"),
                  mins=format(sl["minutes_from_sunrise"], ".1f")) + '</p>'
              f'<p><strong>{L("jm.wealth")}</strong></p><ul>{ylist(y["wealth_HL"])}</ul>'
              f'<p><strong>{L("jm.power")}</strong></p><ul>{ylist(y["power_GL"])}</ul>'
              f'{notes}<p class="small">{esc(y["rule"])}</p>')

    nd = j["narayana_dasa"]

    def flags(fs: list[str]) -> str:
        return ', '.join(_flag(f) for f in fs) or '&ndash;'
    drow = "".join(
        f"<tr{_NOW if p['is_current'] else ''}><td>{_S(p['sign'])}{now if p['is_current'] else ''}</td>"
        f"<td>{p['house_from_lagna']}</td><td>{p['years']}</td><td>{p['cycle']}</td><td>{_fmt_date(p['start'])}</td>"
        f"<td>{_fmt_date(p['end'])}</td><td>{flags(p['flags'])}</td></tr>" for p in nd["periods"])
    cur = next((p for p in nd["periods"] if p["is_current"]), None)
    antar = ""
    if cur:
        arow2 = "".join(
            f"<tr{_NOW if a['is_current'] else ''}><td>{_S(a['sign'])}{now if a['is_current'] else ''}</td>"
            f"<td>{_fmt_date(a['start'])}</td><td>{_fmt_date(a['end'])}</td><td>{flags(a['flags'])}</td></tr>"
            for a in cur["antardashas"])
        antar = (f'<h3>{L("jm.antar", sign=S(cur["sign"]))}</h3><table class="data"><thead><tr>'
                 f'{_th("sign", "from", "to", "flags")}</tr></thead><tbody>{arow2}</tbody></table>')
    narayana = (f'<h3>{L("jm.narayana")}</h3><p>'
                + L("jm.nd_start", seed=S(nd["seed"]), seed_is=_lab(nd["seed_is"]), direction=_lab(nd["direction"]))
                + '</p>'
                f'<table class="data"><thead><tr>{_th("dasa_sign", "house", "years", "cycle", "from", "to", "flags")}'
                f'</tr></thead><tbody>{drow}</tbody></table>{antar}'
                f'<p class="small">{L("jm.flags_note")}</p>')

    return (f'<div class="section page-break"><h2>{L("jm.title")}</h2>'
            f'{karakas}{arudhas}{lagnas}{narayana}<p class="small">{esc(j["note"])}</p></div>')


def _varshaphal_ai(md: str | None) -> str:
    if not md:
        return ""
    return (f'<div class="section page-break"><h2>{L("ai.varsha_title")}</h2>'
            f'<p class="small">{L("ai.varsha_note")}</p>{_md(md)}</div>')


def _predictions(k: dict, md: str | None) -> str:
    if md:
        return (f'<div class="section page-break"><h2>{L("ai.report_title")}</h2>'
                f'{_md(md)}</div>')
    preds = k.get("predictions", {})
    areas = preds.get("areas", {})
    blocks = []
    if preds.get("summary"):
        blocks.append(f'<p><em>{html.escape(preds["summary"])}</em></p>')
    for area, lines in areas.items():
        items = "".join(f"<li>{html.escape(l)}</li>" for l in lines)
        blocks.append(f'<div class="area"><h3>{html.escape(area)}</h3><ul>{items}</ul></div>')
    return f'<div class="section page-break"><h2>{L("pred.title")}</h2>{"".join(blocks)}</div>'


def _remedies(k: dict, md: str | None) -> str:
    title = L("rem.title")
    if md:
        return f'<div class="section page-break"><h2>{title}</h2>{_md(md)}</div>'
    r = k.get("remedies")
    if not r:
        return ""
    # Functional classification table
    frows = []
    for pl, fn in r["functional"].items():
        cls = "yk" if fn["is_yogakaraka"] else ("ben" if fn["nature"] == "Benefic" else ("mal" if fn["nature"] == "Malefic" else ""))
        label = term_label("nature", fn["nature"]) + (f" / {term_label('badge', 'Maraka')}" if fn["is_maraka"] else "")
        frows.append(f'<tr><td>{_P(pl)}</td><td><span class="chip {cls}">{label}</span></td>'
                     f'<td>{", ".join(str(h) for h in fn["owned_houses"]) or "—"}</td></tr>')
    func_tbl = (f'<h3>{L("rem.functional", lagna=html.escape(S(r["lagna"])))}</h3>'
                f'<table class="data"><thead><tr>{_th("planet", "nature", "owns_houses")}</tr></thead>'
                f'<tbody>{"".join(frows)}</tbody></table>')

    mantra_items = "".join(
        f'<li><strong>{_P(m["planet"])}</strong> ({m["deity"]}) — <em>{html.escape(m["beej_mantra"])}</em>. '
        f'{html.escape(m["when"])}. <span class="small">{html.escape(m["reason"])}</span></li>'
        for m in r["mantras"]) or f'<li>{L("rem.no_mantra")}</li>'

    daana_items = "".join(
        f'<li><strong>{_P(d["planet"])}</strong>: '
        + L("rem.donate", items=html.escape(d["items"]), day=html.escape(d["day"]))
        + f' <span class="small">{html.escape(d["reason"])}</span></li>'
        for d in r["daana"]) or f'<li>{L("rem.no_daana")}</li>'

    gem_rec = "".join(
        f'<li><strong>{_P(g["planet"])} — {html.escape(g["stone"])}</strong>{" ★" if g["priority"] else ""}: '
        + L("rem.wear", metal=html.escape(g["metal"]), finger=html.escape(g["finger"]), day=html.escape(g["day"]))
        + f' <span class="small">{html.escape(g["reason"])}</span></li>'
        for g in r["gemstones"]["recommended"]) or f'<li>{L("rem.no_gem")}</li>'

    gem_caut = "".join(
        f'<li><strong>{L("rem.avoid", stone=html.escape(g["stone"]), planet=_P(g["planet"]))}</strong>: '
        f'<span class="small">{html.escape(g["reason"])}</span></li>'
        for g in r["gemstones"]["cautions"]) or f'<li>{L("rem.none")}</li>'

    notes = "".join(f"<li>{html.escape(n)}</li>" for n in r.get("notes", []))

    return f"""
    <div class="section page-break"><h2>{title}</h2>
      {func_tbl}
      <h3>{L("rem.mantras")}</h3><ul>{mantra_items}</ul>
      <h3>{L("rem.daana")}</h3><ul>{daana_items}</ul>
      <h3>{L("rem.gems_rec")}</h3><ul>{gem_rec}</ul>
      <h3>{L("rem.gems_caut")}</h3><ul>{gem_caut}</ul>
      <h3>{L("rem.notes")}</h3><ul>{notes}</ul>
    </div>"""


# ---------------------------------------------------------------- specialized systems
def _e(x) -> str:
    return html.escape(str(x))


def _plist(names: list[str]) -> str:
    return ", ".join(_e(_P(n)) for n in names) if names else L("sp.none")


def _bcp(b: dict | None) -> str:
    if not b:
        return ""
    facts = [
        (L("sp.bcp.active"), f'{ordinal(b["house"])} · {_e(_S(b["sign"]))}'),
        (L("sp.occupants"), _plist(b["occupants"])),
        (L("th.lord"), L("sp.bcp.lord_line", lord=_e(_P(b["lord"])), house=ordinal(b["lord_house"]),
                         sign=_e(_S(b["lord_sign"])),
                         owns=", ".join(ordinal(h) for h in b["lord_house_lordships"]))
         if b["lord_house_lordships"] else
         L("sp.bcp.lord_only", lord=_e(_P(b["lord"])), house=ordinal(b["lord_house"]), sign=_e(_S(b["lord_sign"])))),
        (L("sp.bcp.aspected_by"), _plist(b["aspected_by"])),
    ]
    if b.get("sav") is not None:
        facts.append((L("sp.bcp.sav"), _e(b["sav"])))
    card = "".join(f"<tr><td><strong>{k}</strong></td><td>{v}</td></tr>" for k, v in facts)
    rows = []
    for u in b["upcoming"]:
        cur = u["running_year"] == b["running_year"]
        star = " &#9733;" if cur else ""
        rows.append(f'<tr><td>{_e(u["running_year"])}{star}</td><td>{ordinal(u["house"])}</td>'
                    f'<td>{_e(_S(u["sign"]))}</td><td>{_e(_fmt_date(u["start"]))}</td>'
                    f'<td>{_e(_fmt_date(u["end"]))}</td></tr>')
    return (f'<div class="section page-break"><h2>{L("sp.bcp.title")}</h2>'
            f'<p class="small">{L("sp.bcp.intro")}</p>'
            f'<p><strong>{L("sp.running", n=_e(b["running_year"]), start=_e(_fmt_date(b["year_start"])), end=_e(_fmt_date(b["year_end"])))}</strong></p>'
            f'<div class="card"><table class="data"><tbody>{card}</tbody></table></div>'
            f'<h3>{L("sp.bcp.upcoming")}</h3>'
            f'<table class="data"><thead><tr><th>{L("sp.th.year")}</th>{_th("house", "sign", "from", "to")}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def _ring_name(ring: str) -> str:
    return _e(term_label("term", "Lagna") if ring == "Lagna" else _P(ring))


def _sudarshana_svg(rings: list[dict]) -> str:
    """Three concentric rings (inner Lagna, middle Moon, outer Sun), twelve fixed
    sign sectors clockwise from Aries at the top. Each sector carries its house
    number counted from that ring's base sign; the year's sign is shaded."""
    import math
    cx = cy = 150
    radii = [(38, 70), (70, 102), (102, 134)]
    out = []

    def pt(r: float, deg: float) -> tuple[float, float]:
        a = math.radians(deg - 90)
        return cx + r * math.cos(a), cy + r * math.sin(a)

    for (r0, r1), ring in zip(radii, rings):
        for i in range(12):
            a0, a1 = i * 30, (i + 1) * 30
            x0, y0 = pt(r1, a0); x1, y1 = pt(r1, a1); x2, y2 = pt(r0, a1); x3, y3 = pt(r0, a0)
            active = i == ring["sign_index"]
            cls = ' class="sud-active"' if active else ""
            fill = "#e9c46a" if active else "#fbf7ec"
            out.append(f'<path{cls} d="M{x0:.1f},{y0:.1f} A{r1},{r1} 0 0,1 {x1:.1f},{y1:.1f} '
                       f'L{x2:.1f},{y2:.1f} A{r0},{r0} 0 0,0 {x3:.1f},{y3:.1f} Z" '
                       f'fill="{fill}" stroke="#c9a86a" stroke-width="0.8"/>')
            hx, hy = pt((r0 + r1) / 2, a0 + 15)
            house = (i - ring["base_sign_index"]) % 12 + 1
            weight = "bold" if house == 1 else "normal"
            out.append(f'<text x="{hx:.1f}" y="{hy + 3:.1f}" font-size="8" font-weight="{weight}" '
                       f'text-anchor="middle" fill="#3b3561">{house}</text>')
    for i in range(12):
        lx, ly = pt(144, i * 30 + 15)
        out.append(f'<text x="{lx:.1f}" y="{ly + 3:.1f}" font-size="7.5" text-anchor="middle" '
                   f'fill="#6b6690">{i + 1}</text>')
    labels = "".join(f'<text x="{cx}" y="{cy - 22 + 12 * n:.1f}" font-size="7.5" text-anchor="middle" '
                     f'fill="#3b3561">{_ring_name(r["ring"])}</text>' for n, r in enumerate(rings))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300" viewBox="0 0 300 300">'
            f'{"".join(out)}{labels}</svg>')


def _sudarshana(sd: dict | None) -> str:
    if not sd:
        return ""
    rings = sd["rings"]
    rrows = "".join(
        f'<tr><td>{_ring_name(r["ring"])}</td><td>{_e(_S(r["base_sign"]))}</td><td>{_e(_S(r["sign"]))}</td>'
        f'<td>{_e(_P(r["lord"]))}</td><td>{ordinal(r["house_from_lagna"])}</td><td>{_plist(r["occupants"])}</td></tr>'
        for r in rings)
    if sd["confluence"]:
        conf = "; ".join(L("sp.sud.confluence_line", sign=_e(_S(c["sign"])),
                           rings=", ".join(_ring_name(x) for x in c["rings"])) for c in sd["confluence"])
    else:
        conf = L("sp.sud.no_confluence")
    mrows = []
    for m in sd["months"]:
        star = " &#9733;" if m["current"] else ""
        cells = "".join(f'<td>{_e(_S(m["signs"][r["ring"]]))}</td>' for r in rings)
        mrows.append(f'<tr><td>{_e(m["month"])}{star}</td><td>{_e(_fmt_date(m["start"]))}</td>'
                     f'<td>{_e(_fmt_date(m["end"]))}</td>{cells}</tr>')
    ring_heads = "".join(f"<th>{_ring_name(r['ring'])}</th>" for r in rings)
    return (f'<div class="section page-break"><h2>{L("sp.sud.title")}</h2>'
            f'<p class="small">{L("sp.sud.intro")}</p>'
            f'<p><strong>{L("sp.running", n=_e(sd["running_year"]), start=_e(_fmt_date(sd["year_start"])), end=_e(_fmt_date(sd["year_end"])))}</strong></p>'
            f'<div style="text-align:center">{_sudarshana_svg(rings)}</div>'
            f'<p class="small" style="text-align:center">{L("sp.sud.legend")}</p>'
            f'<table class="data"><thead><tr><th>{L("sp.sud.ring")}</th><th>{L("sp.sud.base")}</th>'
            f'<th>{L("sp.sud.year_sign")}</th>{_th("lord")}<th>{L("sp.sud.from_lagna")}</th>'
            f'<th>{L("sp.occupants")}</th></tr></thead><tbody>{rrows}</tbody></table>'
            f'<p><strong>{L("sp.sud.confluence")}:</strong> {conf}</p>'
            f'<h3>{L("sp.sud.months")}</h3>'
            f'<table class="data"><thead><tr><th>{L("sp.sud.month")}</th>{_th("from", "to")}{ring_heads}</tr></thead>'
            f'<tbody>{"".join(mrows)}</tbody></table></div>')


def _bnn_links(links: list[dict]) -> str:
    if not links:
        return L("sp.none")
    out = []
    for l in links:
        bits = [L("sp.bnn.rel." + l["relation"])]
        if l.get("position"):
            bits.append(L("sp.bnn.rel." + l["position"]))
        if l["via_retrograde"]:
            bits.append(L("sp.bnn.rel.via_retrograde"))
        out.append(f'{_e(_P(l["planet"]))} ({", ".join(bits)})')
    return "; ".join(out)


def _bnn_acts(acts: list[dict]) -> str:
    return ", ".join(f'{_e(_P(a["planet"]))} ({L("sp.bnn.rel." + a["relation"])})' for a in acts) or L("sp.none")


def _bnn(b: dict | None) -> str:
    if not b:
        return ""
    retro = f' <span class="muted">({L("sp.bnn.retro")})</span>'
    drows = "".join(
        f'<tr><td><strong>{L("sp.bnn.dir." + d["direction"])}</strong></td>'
        f'<td>{", ".join(_e(_S(x)) for x in d["signs"])}</td>'
        f'<td>{", ".join(_e(_P(p["planet"])) + " " + _e(_S(p["sign"])) + " " + format(p["degree"], ".1f") + "°" for p in d["planets"]) or L("sp.none")}</td></tr>'
        for d in b["directions"])
    krows = "".join(
        f'<tr><td><strong>{_e(_P(c["planet"]))}</strong><br><span class="small">{L("sp.bnn.kar." + c["planet"])}</span></td>'
        f'<td>{_e(_S(c["sign"]))} {format(c["degree"], ".1f")}°{retro if c["retrograde"] else ""}</td>'
        f'<td>{_bnn_links(c["links"])}</td></tr>'
        for c in b["karakas"])
    ex = "; ".join(L("sp.bnn.exchange_line", a=_e(_P(x["planets"][0])), b=_e(_P(x["planets"][1])),
                     sa=_e(_S(x["signs"][0])), sb=_e(_S(x["signs"][1]))) for x in b["exchanges"]) or L("sp.none")
    cur = "".join(
        f'<p>{L("sp.bnn.now_line", planet=_e(_P(c["planet"])), sign=_e(_S(c["sign"])))}'
        f'{retro if c["retrograde"] else ""}: {_bnn_acts(c["activates"])}</p>'
        for c in b["transits"]["current"])
    urows = "".join(
        f'<tr><td>{_e(_fmt_date(u["date"]))}</td><td>{_e(_P(u["planet"]))}{retro if u.get("retrograde") else ""}</td>'
        f'<td>{_e(_S(u["sign"]))}</td>'
        f'<td>{_bnn_acts(u["activates"])}</td></tr>'
        for u in b["transits"]["upcoming"])
    upcoming = (f'<table class="data"><thead><tr><th>{L("sp.bnn.date")}</th>{_th("planet", "sign")}'
                f'<th>{L("sp.bnn.activates")}</th></tr></thead><tbody>{urows}</tbody></table>') if urows else ""
    return (f'<div class="section page-break"><h2>{L("sp.bnn.title")}</h2>'
            f'<p class="small">{L("sp.bnn.intro")}</p>'
            f'<h3>{L("sp.bnn.directions")}</h3>'
            f'<table class="data"><thead><tr><th>{L("sp.bnn.direction")}</th><th>{L("sp.bnn.signs")}</th>'
            f'{_th("planet")}</tr></thead><tbody>{drows}</tbody></table>'
            f'<h3>{L("sp.bnn.karakas")}</h3><p class="small">{L("sp.bnn.karakas_note")}</p>'
            f'<table class="data md"><thead><tr><th>{L("sp.bnn.karaka")}</th><th>{L("sp.bnn.placement")}</th>'
            f'<th>{L("sp.bnn.links")}</th></tr></thead><tbody>{krows}</tbody></table>'
            f'<p><strong>{L("sp.bnn.exchanges")}:</strong> {ex}</p>'
            + (f'<h3>{L("sp.bnn.transits")}</h3><p class="small">{L("sp.bnn.transits_note")}</p>{cur}{upcoming}'
               if cur or upcoming else "")
            + '</div>')


KP_NOTES = ("children_without_marriage",)


def _kp_lords(c: dict) -> str:
    return " → ".join(_e(_P(c[k])) for k in ("sign_lord", "star_lord", "sub_lord"))


def _kp_house_sig(rows: list | None) -> str:
    """KP house significators: for each house the planets at levels A (strongest) to D."""
    if not rows:
        return ""
    ps = lambda xs: ", ".join(_e(_P(x)) for x in xs) or "—"
    body = "".join(f'<tr><td><strong>{int(h["house"])}</strong></td>'
                   + "".join(f'<td>{ps(h[lv])}</td>' for lv in "ABCD") + "</tr>" for h in rows)
    return (f'<h3>{L("sp.kp.house_sig")}</h3><p class="small">{L("sp.kp.house_sig_note")}</p>'
            f'<table class="data"><thead><tr>{_th("house")}<th>A</th><th>B</th><th>C</th><th>D</th></tr></thead>'
            f'<tbody>{body}</tbody></table>')


def _kp(kp: dict | None) -> str:
    if not kp:
        return ""
    head = f'<div class="section page-break"><h2>{L("sp.kp.title")}</h2>'
    if not kp.get("available"):
        return head + f'<p>{L("sp.kp.unavailable")}</p></div>'
    hs = lambda xs: ", ".join(str(int(x)) for x in xs) or "—"
    crow = "".join(
        f'<tr><td><strong>{int(c["house"])}</strong></td><td>{_e(_S(c["sign"]))} {format(c["degree"], ".2f")}°</td>'
        f'<td>{_e(_P(c["sign_lord"]))}</td><td>{_e(_P(c["star_lord"]))}</td><td>{_e(_P(c["sub_lord"]))}</td></tr>'
        for c in kp["cusps"])
    prow = "".join(
        f'<tr><td><strong>{_e(_P(p["planet"]))}</strong>{" " + L("retro_abbr") if p["retrograde"] and p["planet"] not in ("Rahu", "Ketu") else ""}</td>'
        f'<td>{_e(_S(p["sign"]))} {format(p["degree"], ".2f")}°</td><td>{int(p["house"])}</td>'
        f'<td>{_kp_lords(p)}</td>'
        + "".join(f'<td>{hs(p["signifies"][lv])}</td>' for lv in "ABCD") + '</tr>'
        for p in kp["planets"])
    rp = kp["ruling_planets"]

    def window(w: dict) -> str:
        star = lambda l: _e(_P(l)) + ("★" if l in w["ruling"] else "")
        return f'{star(w["mahadasha"])}–{star(w["antardasha"])}: {_e(_fmt_date(w["start"]))} – {_e(_fmt_date(w["end"]))}'

    erow = "".join(
        f'<tr><td><strong>{L("sp.kp.ev." + e["id"])}</strong><br><span class="small">{L("sp.kp.cusp")} {int(e["cusp"])}</span></td>'
        f'<td>{hs(e["group"])} <span class="muted">({hs(e["negating"])})</span></td>'
        f'<td>{_e(_P(e["sub_lord"]))} ({hs(e.get("sub_lord_houses", []))}) → {_e(_P(e["sub_lord_star_lord"]))} ({hs(e["star_lord_houses"])})</td>'
        f'<td><strong>{L("sp.kp.v." + e["verdict"])}</strong></td>'
        f'<td class="small">{"<br>".join(window(w) for w in e["windows"]) or ("—" if e["verdict"] == "not_promised" else L("sp.kp.no_windows"))}</td></tr>'
        for e in kp["events"])
    return (head + f'<p class="small">{L("sp.kp.intro")}</p>'
            f'<h3>{L("sp.kp.cusps")}</h3>'
            f'<table class="data"><thead><tr><th>{L("sp.kp.cusp")}</th><th>{L("sp.kp.position")}</th>'
            f'<th>{L("sp.kp.sign_lord")}</th><th>{L("sp.kp.star_lord")}</th><th>{L("sp.kp.sub_lord")}</th></tr></thead>'
            f'<tbody>{crow}</tbody></table>'
            f'<h3>{L("sp.kp.planets")}</h3><p class="small">{L("sp.kp.levels_note")}</p>'
            f'<table class="data"><thead><tr>{_th("planet")}<th>{L("sp.kp.position")}</th><th>{L("sp.kp.bhava")}</th>'
            f'<th>{L("sp.kp.sign_lord")} → {L("sp.kp.star_lord")} → {L("sp.kp.sub_lord")}</th>'
            '<th>A</th><th>B</th><th>C</th><th>D</th></tr></thead>'
            f'<tbody>{prow}</tbody></table>'
            + _kp_house_sig(kp.get("house_significators"))
            + f'<h3>{L("sp.kp.events")}</h3><p class="small">{L("sp.kp.events_note")}</p><p class="small"><em>{L("sp.kp.tested_note")}</em></p>'
            f'<table class="data md"><thead><tr><th>{L("sp.kp.event")}</th><th>{L("sp.kp.houses")}</th>'
            f'<th>{L("sp.kp.chain")}</th><th>{L("sp.kp.verdict")}</th><th>{L("sp.kp.windows")}</th></tr></thead>'
            f'<tbody>{erow}</tbody></table>'
            + "".join(f'<p class="small"><strong>⚠</strong> {L("sp.kp.note." + n)}</p>'
                      for n in kp.get("notes", []) if n in KP_NOTES)
            + f'<h3>{L("sp.kp.ruling")}</h3><p class="small">{L("sp.kp.ruling_note", date=_e(_fmt_date(rp["at"])))}</p>'
            f'<p>{L("sp.kp.day_lord")}: {_e(_P(rp["day_lord"]))} · {L("sp.kp.asc")}: {_kp_lords(rp["asc"])} · '
            f'{L("sp.kp.moon")}: {_kp_lords(rp["moon"])}'
            + (f' · {L("sp.kp.nodes")}: {", ".join(_e(_P(n)) for n in rp["nodes"])}' if rp["nodes"] else "")
            + f'</p><p><strong>{L("sp.kp.all")}:</strong> {", ".join(_e(_P(x)) for x in rp["planets"])}</p></div>')


SECTION_IDS: dict[str, list[str]] = {
    "core": ["vimshottari", "yogini", "ashtottari", "chara", "kalachakra", "yogas", "strength",
             "ashtakavarga", "varshaphal", "gochar", "jaimini", "predictions"],
    "specialized": ["bcp", "sudarshana", "bnn", "kp"],
}
ALL_SECTIONS = frozenset(SECTION_IDS["core"] + SECTION_IDS["specialized"])


def build_report_html(kundali: dict, *args, **kwargs) -> str:
    """Render the report with every date on the birth place's calendar."""
    with birthzone.use(birthzone.from_meta(kundali.get("meta") or {})):
        return _build_report_html(kundali, *args, **kwargs)


def _build_report_html(
    kundali: dict, chart_style: str = "north", rectified: bool = False,
    predictions_markdown: str | None = None, remedies_markdown: str | None = None,
    varshaphal_markdown: str | None = None, sections: list[str] | None = None,
) -> str:
    """Render the report. ``sections`` (ids from SECTION_IDS) picks the optional
    sections; None means all of them. Cover, charts and planets always appear."""
    style = chart_style if chart_style in ("north", "south") else "north"
    want = ALL_SECTIONS if sections is None else frozenset(sections)

    def on(sid: str, build) -> str:
        return build() if sid in want else ""

    secondary = tuple(x for x in ("yogini", "ashtottari", "chara", "kalachakra") if x in want)
    sp = kundali.get("specialized") or {}
    parts = [
        _cover(kundali, rectified),
        _charts(kundali, style),
        _planet_table(kundali),
        on("vimshottari", lambda: _dasha_table(kundali)),
        _more_dashas(kundali, secondary) if secondary else "",
        on("yogas", lambda: _yogas(kundali)),
        on("strength", lambda: _strength(kundali)),
        on("ashtakavarga", lambda: _ashtakavarga(kundali)),
        on("varshaphal", lambda: _varshaphal(kundali) + _varshaphal_ai(varshaphal_markdown)),
        on("gochar", lambda: _gochar(kundali)),
        on("jaimini", lambda: _jaimini(kundali)),
        on("predictions", lambda: _predictions(kundali, predictions_markdown)
           # The AI horoscope report carries its own functionally-filtered
           # Remedies section (8), so a separate remedies section would duplicate it.
           + ("" if predictions_markdown else _remedies(kundali, remedies_markdown))),
        on("bcp", lambda: _bcp(sp.get("bcp"))),
        on("sudarshana", lambda: _sudarshana(sp.get("sudarshana"))),
        on("bnn", lambda: _bnn(kundali.get("bnn"))),
        on("kp", lambda: _kp(kundali.get("kp"))),
    ]
    disclaimer = ('<p class="small" style="margin-top:14px;text-align:center;">'
                  f'{L("disclaimer")}</p>')
    css = _CSS.replace("__FOOTER__", f'"{L("footer.prefix")}" counter(page) "{L("footer.of")}" counter(pages)')
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{css}</style></head>
    <body>{''.join(parts)}{disclaimer}</body></html>"""
