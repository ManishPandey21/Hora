"""HTML for the Panchang day PDF.

Renders a result of ``engine.panchang.compute_panchang`` (plus ``meta``); never
recomputes. Identifiers are English in the data and translated here through the
glossary; every interpolated value is escaped.
"""
from __future__ import annotations

import html
from datetime import datetime

from .i18n import ordinal, planet, sign, term
from .report import _CSS, L, _date

_EXTRA_CSS = """
.limbs td:first-child, .times td:first-child { width: 28%; color: #6b6690; }
.q-good { color: #047857; } .q-bad { color: #be123c; } .q-neutral { color: #6b6690; }
.two { width: 100%; border-collapse: collapse; } .two > tbody > tr > td { vertical-align: top; width: 50%; padding: 0 5px; }
"""


def _e(s) -> str:
    return html.escape(str(s))


def _hm(iso: str | None) -> str:
    """'HH:MM', with the date added when it is not the Panchang day."""
    if not iso:
        return "—"
    t = datetime.fromisoformat(iso)
    return t.strftime("%H:%M")


def _until(iso: str, day: str) -> str:
    t = datetime.fromisoformat(iso)
    s = t.strftime("%H:%M")
    return s if t.date().isoformat() == day else f"{_date(t)}, {s}"


def _limb_rows(rows: list[dict], label, day: str) -> str:
    return "<br>".join(f"{_e(label(r))} — {_e(L('pc.until', time=_until(r['end'], day)))}" for r in rows)


def _tithi(r: dict) -> str:
    return f"{term('paksha', r['paksha'])} {term('tithi', r['name'])}"


def _span(p: dict) -> str:
    return f"{_hm(p['start'])}–{_hm(p['end'])}"


def build_panchang_html(p: dict) -> str:
    day = p["date"]
    d = datetime.fromisoformat(day)
    meta = p.get("meta") or {}
    lm, sv = p["lunar_month"], p["samvat"]
    month = L("pc.month_value", amanta=_e(term("lunar_month", lm["amanta"])),
              purnimanta=_e(term("lunar_month", lm["purnimanta"])))
    if lm.get("adhika"):
        month += f" · {_e(L('pc.adhika'))}"

    limbs = [
        (L("pc.tithi"), _limb_rows(p["tithi"], _tithi, day)),
        (L("pc.vara"), _e(term("weekday", p["weekday"]))),
        (L("pc.nakshatra"), _limb_rows(p["nakshatra"], lambda r: term("nakshatra", r["name"]), day)),
        (L("pc.yoga"), _limb_rows(p["yoga"], lambda r: term("panchang_yoga", r["name"]), day)),
        (L("pc.karana"), _limb_rows(p["karana"], lambda r: term("karana", r["name"]), day)),
    ]
    times = [
        (L("pc.sunrise"), _e(_hm(p["sunrise"]))), (L("pc.sunset"), _e(_hm(p["sunset"]))),
        (L("pc.moonrise"), _e(_hm(p.get("moonrise")))), (L("pc.moonset"), _e(_hm(p.get("moonset")))),
        (L("pc.sun_sign"), _e(sign(p["sun_sign"]))),
        (L("pc.moon_sign"), _limb_rows(p["moon_sign"], lambda r: sign(r["sign"]), day)),
        (L("pc.month"), month),
        (L("pc.samvat_label"), _e(L("pc.samvat", vikram=sv["vikram"], shaka=sv["shaka"]))),
    ]
    per = p["periods"]
    bad = [(L("pc.rahu_kaal"), _span(per["rahu_kaal"])), (L("pc.yamaganda"), _span(per["yamaganda"])),
           (L("pc.gulika"), _span(per["gulika"])),
           (L("pc.durmuhurta"), ", ".join(_span(x) for x in per["durmuhurta"]))]
    good = [(L("pc.abhijit"), _span(per["abhijit"]) if per.get("abhijit") else L("pc.no_abhijit"))]

    def table(rows, cls):
        return f'<table class="data {cls}"><tbody>' + "".join(
            f"<tr><td>{_e(a)}</td><td>{b if cls == 'limbs' or cls == 'times' else _e(b)}</td></tr>" for a, b in rows) + "</tbody></table>"

    def chog(rows):
        return "".join(
            f'<tr><td>{_e(_span(c))}</td><td class="q-{_e(c["quality"]) if c["quality"] in ("good", "bad", "neutral") else "neutral"}">'
            f'{_e(term("choghadiya", c["name"]))}</td><td>{_e(L("pc.q." + c["quality"]) if c["quality"] in ("good", "bad", "neutral") else "")}</td></tr>'
            for c in rows)

    horas = "".join(f"<tr><td>{_e(_span(h))}</td><td>{_e(planet(h['lord']))}</td></tr>" for h in p["hora"])
    th = lambda *ks: "".join(f"<th>{_e(L(k))}</th>" for k in ks)  # noqa: E731

    tz = p.get("tz_offset_hours", 0)
    tz_s = f"{'+' if tz >= 0 else '−'}{int(abs(tz)):02d}:{int(round(abs(tz) % 1 * 60)):02d}"
    body = f"""
    <div class="section"><h1>{_e(L("pc.title"))}</h1>
    <p class="small">{_e(L("pc.subtitle", date=_date(d, long_month=True), weekday=term("weekday", p["weekday"]), place=meta.get("place") or f"{p['latitude']:.2f}, {p['longitude']:.2f}"))}</p>
    <h2>{_e(L("pc.limbs"))}</h2>{table(limbs, "limbs")}
    <h2>{_e(L("pc.sun_moon"))}</h2>{table(times, "times")}
    <h2>{_e(L("pc.periods"))}</h2>
    <table class="two"><tr><td><h3>{_e(L("pc.inauspicious"))}</h3>{table(bad, "plain")}</td>
    <td><h3>{_e(L("pc.auspicious"))}</h3>{table(good, "plain")}</td></tr></table>
    </div>
    <div class="section page-break"><h2>{_e(L("pc.choghadiya"))}</h2>
    <table class="two"><tr>
    <td><h3>{_e(L("pc.day"))}</h3><table class="data"><thead><tr>{th("pc.time", "pc.choghadiya_one", "pc.quality")}</tr></thead><tbody>{chog(p["choghadiya"]["day"])}</tbody></table></td>
    <td><h3>{_e(L("pc.night"))}</h3><table class="data"><thead><tr>{th("pc.time", "pc.choghadiya_one", "pc.quality")}</tr></thead><tbody>{chog(p["choghadiya"]["night"])}</tbody></table></td>
    </tr></table>
    <h2>{_e(L("pc.hora"))}</h2>
    <table class="data"><thead><tr>{th("pc.time", "pc.lord")}</tr></thead><tbody>{horas}</tbody></table>
    <p class="small">{_e(L("pc.note", tz=tz_s, ayanamsa=p.get("ayanamsa", "lahiri")))}</p>
    </div>"""
    css = _CSS.replace("__FOOTER__", f'"{L("footer.prefix")}" counter(page) "{L("footer.of")}" counter(pages)') + _EXTRA_CSS
    return f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{css}</style></head><body>{body}</body></html>'
