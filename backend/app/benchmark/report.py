"""Render the audit + blind-evaluation results as a Markdown / HTML validation report."""

from __future__ import annotations

from .. import report as kreport  # reuse the _md -> HTML converter + CSS


def _bar(score: int) -> str:
    filled = round(score / 10)
    return "█" * filled + "·" * (10 - filled)


def report_markdown(audit_res: dict | None, eval_res: dict | None) -> str:
    lines: list[str] = ["# Blind Validation & Benchmarking Report", ""]

    if audit_res:
        lines += ["## 1. Engine Math Audit (pyswisseph · Lahiri)", ""]
        lines.append(
            f"Tolerance **±{audit_res['tolerance_deg']}°** · baseline "
            f"{'present' if audit_res['baseline_present'] else 'MISSING'} · "
            f"**{audit_res['total_passed']} passed / {audit_res['total_failed']} failed**."
        )
        lines.append("")
        lines.append("| Blind ID | Real Name | Lagna | Checks | Result |")
        lines.append("|---|---|---|---|---|")
        for r in audit_res["subjects"]:
            res = "✅ pass" if r["failed"] == 0 else f"❌ {r['failed']} fail"
            lines.append(f"| {r['blind_id']} | {r['name']} | {r['lagna']} | "
                         f"{r['passed']}/{r['passed'] + r['failed']} | {res} |")
        fails = [(r, c) for r in audit_res["subjects"] for c in r["checks"] if not c["ok"]]
        if fails:
            lines += ["", "**Failing checks:**"]
            for r, c in fails:
                lines.append(f"- {r['blind_id']} · {c['name']} ({c['kind']}): {c['detail']}")
        lines.append("")

    if eval_res:
        a = eval_res["averages"]
        lines += ["## 2. Blind Prediction Scorecard", ""]
        lines.append(
            f"Evaluated **{eval_res['evaluated']}** locked blind predictions. "
            f"Averages — Domain **{a['domain']}** · Timing **{a['timing']}** · "
            f"Grounding **{a['grounding']}** · **Overall {a['overall']}/100**."
        )
        if eval_res.get("missing_locked_runs"):
            lines.append(f"\n> Missing locked runs (not yet blind-run): "
                         f"{', '.join(eval_res['missing_locked_runs'])}")
        lines.append("")
        lines.append("| Blind ID → Real Name | Domain | Timing | Grounding | Overall |")
        lines.append("|---|---|---|---|---|")
        for r in eval_res["subjects"]:
            s = r["scores"]
            lines.append(f"| {r['blind_id']} → {r['name']} | {s['domain']} | {s['timing']} | "
                         f"{s['grounding']} | **{s['overall']}** {_bar(s['overall'])} |")
        lines.append("")

        for r in eval_res["subjects"]:
            s = r["scores"]
            lines += [f"### {r['blind_id']} → {r['name']}  —  Overall {s['overall']}/100", ""]
            dom = r["domain"]
            lines.append(f"**Domain ({s['domain']}):** predicted archetype "
                         f"*“{dom['predicted_archetype']}”* → actual *{r['actual_domain']}*. "
                         f"Matched tags: {', '.join(dom['matched_tags']) or '—'}.")
            lines.append("")
            lines.append("**Predicted event windows vs. actual milestones (±1 yr):**")
            lines.append("")
            lines.append("| Actual milestone | Type | Age | Predicted? |")
            lines.append("|---|---|---|---|")
            for row in r["timing"]["rows"]:
                mark = "✅ " + row["by"]["window"] if row["matched"] else "— miss"
                lines.append(f"| {row['milestone']} | {row['type']} | {row['age']} | {mark} |")
            lines.append("")
            # predicted events list
            lines.append("**Blind predicted events:**")
            for e in r["prediction"].get("predicted_events", []):
                lines.append(f"- Age {e.get('age_start')}–{e.get('age_end')} · "
                             f"*{e.get('event')}* ({e.get('category')}) — {e.get('bphs_rule', '')[:140]}")
            grd = r["grounding"]
            lines += ["", f"**BPHS grounding ({s['grounding']}):** "
                      f"{grd['correct']}/{grd['verifiable_claims']} cited placements verified"
                      + (f"; {grd['note']}" if grd['note'] else "") + "."]
            if grd["hallucinations"]:
                lines.append("  - ⚠️ Hallucinated/incorrect placements:")
                for h in grd["hallucinations"]:
                    lines.append(f"    - claimed *{h['claim']}* but chart has *{h['actual']}*")
            # tuning notes
            notes = _tuning_notes(r)
            if notes:
                lines += ["", "**Prompt/rule tuning notes:**"]
                lines += [f"- {n}" for n in notes]
            lines.append("")

    lines += ["---",
              "*Birth data is independently sourced (Rodden-rated); the engine shares Swiss "
              "Ephemeris + Lahiri with Jagannatha Hora, so positions are equivalent by "
              "construction. Predictions are classical-tradition tendencies, not deterministic "
              "forecasts.*"]
    return "\n".join(lines)


def _tuning_notes(r: dict) -> list[str]:
    notes = []
    if r["scores"]["timing"] < 60:
        notes.append("Timing weak — tighten the prompt to anchor each predicted window to a "
                     "specific dasha age-range and bias toward Vimshottari MD/AD changes.")
    if r["scores"]["grounding"] < 70:
        if r["grounding"]["hallucinations"]:
            notes.append("Grounding penalised by hallucinated placements — strengthen the "
                         "'cite only placements present in the JSON' instruction.")
        elif r["grounding"]["verifiable_claims"] == 0:
            notes.append("Few parseable placement citations — ask the model to name the planet, "
                         "its house and sign explicitly in each bphs_rule.")
    if r["scores"]["domain"] < 60:
        notes.append("Domain archetype off — reinforce 10th-house / D10 / Lagna-lord reasoning "
                     "for vocation.")
    return notes


def _md_to_html(md: str) -> str:
    """kreport._md plus GitHub-style table support."""
    import html as _html

    out: list[str] = []
    buf: list[str] = []          # non-table lines to hand to kreport._md
    tbl: list[str] = []          # current table block

    def flush_text():
        if buf:
            out.append(kreport._md("\n".join(buf)))
            buf.clear()

    def flush_table():
        if not tbl:
            return
        rows = [r.strip().strip("|").split("|") for r in tbl]
        rows = [[c.strip() for c in r] for r in rows]
        header, body = rows[0], rows[2:] if len(rows) > 2 else []

        def cell(c, tag):
            return f"<{tag}>{kreport._inline(c)}</{tag}>"
        thead = "<tr>" + "".join(cell(c, "th") for c in header) + "</tr>"
        tbody = "".join("<tr>" + "".join(cell(c, "td") for c in r) + "</tr>" for r in body)
        out.append(f"<table class='data'><thead>{thead}</thead><tbody>{tbody}</tbody></table>")
        tbl.clear()

    for line in md.split("\n"):
        if line.lstrip().startswith("|"):
            flush_text()
            tbl.append(line)
        else:
            flush_table()
            buf.append(line)
    flush_text()
    flush_table()
    _ = _html  # (kept for parity; _inline already escapes)
    return "".join(out)


def report_html(audit_res: dict | None, eval_res: dict | None) -> str:
    md = report_markdown(audit_res, eval_res)
    body = _md_to_html(md)
    return (f"<!DOCTYPE html><html><head><meta charset='utf-8'>"
            f"<style>{kreport._CSS}</style></head><body>"
            f"<div class='section'>{body}</div></body></html>")
