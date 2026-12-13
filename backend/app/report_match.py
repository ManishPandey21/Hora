"""HTML for the Kundali matching PDF.

Renders a result from ``engine.matching.compute_match`` (all strings already
localized); it never recomputes anything. Shares the main report's stylesheet.
"""
from __future__ import annotations

import html
from datetime import datetime

from .report import _CSS, L, _date

_EXTRA_CSS = """
.score { text-align: center; margin: 18px 0 6px; }
.score .big { font-size: 40px; color: #1e1b4b; }
.score .max { font-size: 18px; color: #8a86a8; }
.verdict { text-align: center; font-size: 11.5px; margin-bottom: 4px; }
.band { display: inline-block; border-radius: 10px; padding: 1px 10px; font-size: 10px; border: 1px solid #ccc; }
.band.excellent, .band.good, .r-match { background: #ecfdf5; color: #047857; border-color: #a7f3d0; }
.band.average, .r-partial { background: #fffbeb; color: #b45309; border-color: #fde68a; }
.band.low, .r-no { background: #fff1f2; color: #be123c; border-color: #fecdd3; }
.pair { width: 100%; border-collapse: collapse; margin-top: 10px; }
.pair td { vertical-align: top; width: 50%; padding: 0 6px; }
.pill { display: inline-block; border-radius: 9px; padding: 0 7px; font-size: 9px; border: 1px solid #ccc; }
"""


def _e(s) -> str:
    return html.escape(str(s))


def _num(x) -> str:
    """A number for display; anything else is escaped text (the input comes from the client)."""
    try:
        f = float(x)
    except (TypeError, ValueError):
        return _e(x)
    return str(int(f)) if f.is_integer() else f"{f:.1f}"


def _cls(x, allowed: tuple[str, ...]) -> str:
    return x if x in allowed else ""


_BANDS = ("excellent", "good", "average", "low")
_RESULTS = ("match", "partial", "no")


def _person(title: str, p: dict) -> str:
    rows = [
        (L("cover.name"), _e(p.get("name") or "—")),
        (L("match.birth"), _e(p["birth_local"])),
        (L("cover.place"), _e(p.get("place") or "—")),
        (L("match.moonSign"), _e(p["moon_sign"])),
        (L("match.nakshatra"), f'{_e(p["nakshatra"])} &middot; {L("pada")} {_e(p["pada"])}'),
        (L("match.lagna"), _e(p["lagna"])),
    ]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in rows)
    return f'<h3>{_e(title)}</h3><table class="profile">{tr}</table>'


def _kootas(a: dict) -> str:
    rows = "".join(
        f"<tr><td><b>{_e(k['name'])}</b></td><td>{_e(k['bride'])}</td><td>{_e(k['groom'])}</td>"
        f"<td style='text-align:right;white-space:nowrap'>{_num(k['points'])} / {_num(k['max'])}</td><td>{_e(k['meaning'])}</td></tr>"
        for k in a["kootas"])
    rows += (f"<tr><td colspan='3'><b>{L('match.total')}</b></td>"
             f"<td style='text-align:right'><b>{_num(a['total'])} / {_num(a['max'])}</b></td><td></td></tr>")
    head = "".join(f"<th>{L('match.' + h)}</th>" for h in ("koota", "bride", "groom", "points", "meaning"))
    return f'<h2>{L("match.ashtakoota")}</h2><table class="data"><tr>{head}</tr>{rows}</table>'


def _doshas(a: dict) -> str:
    def status(d):
        if not d["present"]:
            return f'<span class="pill r-match">{L("match.absent")}</span>'
        if d["cancelled"]:
            return f'<span class="pill r-partial">{L("match.cancelledLabel")}</span>'
        return f'<span class="pill r-no">{L("match.present")}</span>'
    items = "".join(f"<p><b>{_e(d['name'])}</b> {status(d)}<br/>{_e(d['detail'])}</p>" for d in a["doshas"])
    return f'<h2>{L("match.doshas")}</h2>{items}'


def _porutham(p: dict) -> str:
    rows = ""
    for it in p["items"]:
        ess = f' <span class="pill">{L("match.essential")}</span>' if it["essential"] else ""
        rows += (f"<tr><td><b>{_e(it['name'])}</b>{ess}</td>"
                 f"<td><span class='pill r-{_cls(it['result'], _RESULTS)}'>{_e(it['result_label'])}</span></td>"
                 f"<td>{_e(it['detail'])}</td></tr>")
    head = "".join(f"<th>{L('match.' + h)}</th>" for h in ("porutham", "result", "meaning"))
    score = L("match.poruthamScore", n=_num(p["matched"]), total=_num(p["total"]))
    return (f'<h2>{L("match.porutham")}</h2><p>{score} &middot; {_e(p["verdict"])}</p>'
            f'<table class="data"><tr>{head}</tr>{rows}</table>')


def _additional(m: dict) -> str:
    mg = m["mangal"]
    seventh = "".join(
        f"<td><b>{L('match.' + s['who'])}</b><ul>{''.join(f'<li>{_e(x)}</li>' for x in s['lines'])}</ul></td>"
        for s in m["seventh"])
    return (f'<h2>{L("match.additional")}</h2>'
            f'<h3>{L("match.mangal")}</h3>'
            f'<ul><li><b>{L("match.bride")}:</b> {_e(mg["bride"]["basis"])}</li>'
            f'<li><b>{L("match.groom")}:</b> {_e(mg["groom"]["basis"])}</li></ul>'
            f'<p><b>{_e(mg["verdict"])}</b></p>'
            f'<h3>{L("match.seventh")}</h3><table class="pair"><tr>{seventh}</tr></table>'
            f'<p class="small" style="margin-top:14px">{_e(m["meta"]["rules_note"])}</p>')


def build_match_html(m: dict) -> str:
    a, p = m["ashtakoota"], m["porutham"]
    names = " &amp; ".join(_e(x) for x in (m["bride"].get("name"), m["groom"].get("name")) if x)
    cover = f"""
    <div class="sub" style="text-align:center">{L("match.subtitle")}</div>
    <h1 style="text-align:center">{L("match.title")}</h1>
    <p style="text-align:center">{names}</p>
    <div class="score"><span class="big">{_num(a["total"])}</span><span class="max"> / {_num(a["max"])}</span></div>
    <div class="verdict"><span class="band {_cls(a["band"], _BANDS)}">{_e(a["band_label"])}</span></div>
    <p class="verdict">{_e(a["verdict"])}</p>
    <p class="verdict">{L("match.porutham")}: {L("match.poruthamScore", n=_num(p["matched"]), total=_num(p["total"]))}</p>
    <table class="pair"><tr><td>{_person(L("match.bride"), m["bride"])}</td>
    <td>{_person(L("match.groom"), m["groom"])}</td></tr></table>
    <p class="small" style="margin-top:14px">{L("cover.computed", date=_date(datetime.utcnow()))}</p>"""
    body = cover + _kootas(a) + _doshas(a) + _porutham(p) + _additional(m)
    css = _CSS.replace("__FOOTER__", f'"{L("footer.prefix")}" counter(page) "{L("footer.of")}" counter(pages)')
    lang = m.get("meta", {}).get("lang", "en")
    return (f'<!DOCTYPE html><html lang="{_e(lang)}"><head><meta charset="utf-8"/>'
            f"<style>{css}{_EXTRA_CSS}</style></head><body>{body}</body></html>")
