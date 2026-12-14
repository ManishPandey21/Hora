#!/usr/bin/env python3
"""Blind Validation & Benchmarking CLI.

Usage (from backend/, with the venv active):
  python -m scripts.benchmark audit            # math audit vs baseline/reference
  python -m scripts.benchmark baseline         # (re)generate the engine baseline
  python -m scripts.benchmark blind            # blind LLM predictions (needs API key)
  python -m scripts.benchmark evaluate         # score locked predictions
  python -m scripts.benchmark report -o out.md # write the full Markdown + HTML report
  python -m scripts.benchmark events [f.json]   # do timing/promise rules beat chance on real lives?
  python -m scripts.benchmark all  -o out.md   # audit -> blind (if key) -> evaluate -> report

The blind step requires ANTHROPIC_API_KEY or OPENAI_API_KEY (ANTHROPIC_BASE_URL /
OPENAI_BASE_URL honoured). All other steps are fully offline/deterministic.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

# allow `python scripts/benchmark.py ...` as well as `-m scripts.benchmark`
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.benchmark import audit as audit_mod       # noqa: E402
from app.benchmark import blind as blind_mod        # noqa: E402
from app.benchmark import dataset as ds             # noqa: E402
from app.benchmark import evaluate as eval_mod      # noqa: E402
from app.benchmark import events as events_mod     # noqa: E402
from app.benchmark import llm                        # noqa: E402
from app.benchmark import report as report_mod      # noqa: E402


def cmd_audit(_args):
    res = audit_mod.audit_all()
    print(f"Math audit — {res['total_passed']} passed / {res['total_failed']} failed "
          f"(tol ±{res['tolerance_deg']}°, baseline {'present' if res['baseline_present'] else 'MISSING'})")
    for r in res["subjects"]:
        tag = "OK" if r["failed"] == 0 else f"{r['failed']} FAIL"
        print(f"  {r['blind_id']} {r['name']:22} {r['lagna']:11} {r['passed']}/{r['passed']+r['failed']} [{tag}]")
        for c in r["checks"]:
            if not c["ok"]:
                print(f"      FAIL {c['name']} ({c['kind']}): {c['detail']}")
    return res


def cmd_baseline(_args):
    base = audit_mod.build_baseline()
    with open(ds.BASELINE_PATH, "w", encoding="utf-8") as f:
        json.dump(base, f, indent=2)
    print(f"Baseline written: {ds.BASELINE_PATH} ({len(base['subjects'])} subjects)")
    return base


def cmd_blind(args):
    if not llm.has_llm():
        print("No LLM key set (ANTHROPIC_API_KEY / OPENAI_API_KEY). Blind step skipped.")
        return []
    ids = args.ids.split(",") if args.ids else None
    runs = blind_mod.run_all(blind_ids=ids)
    print(f"Blind predictions locked for {len(runs)} subject(s) via {llm.provider()}:")
    for r in runs:
        ev = r["prediction"].get("predicted_events", [])
        print(f"  {r['blind_id']}: archetype "
              f"'{r['prediction'].get('core_career_domain', {}).get('archetype', '?')}', "
              f"{len(ev)} event windows")
    return runs


def cmd_evaluate(_args):
    res = eval_mod.evaluate_all()
    a = res["averages"]
    print(f"Evaluated {res['evaluated']} locked runs — "
          f"Domain {a['domain']} · Timing {a['timing']} · Grounding {a['grounding']} · "
          f"Overall {a['overall']}/100")
    if res["missing_locked_runs"]:
        print(f"  (no locked run yet: {', '.join(res['missing_locked_runs'])})")
    for r in res["subjects"]:
        s = r["scores"]
        print(f"  {r['blind_id']} -> {r['name']:22} D{s['domain']:>3} T{s['timing']:>3} "
              f"G{s['grounding']:>3}  Overall {s['overall']:>3}")
    return res


def _write_report(audit_res, eval_res, out_path):
    md = report_mod.report_markdown(audit_res, eval_res)
    html = report_mod.report_html(audit_res, eval_res)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(md)
    html_path = os.path.splitext(out_path)[0] + ".html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Report written: {out_path} and {html_path}")


def cmd_report(args):
    audit_res = audit_mod.audit_all()
    eval_res = eval_mod.evaluate_all()
    _write_report(audit_res, eval_res, args.out or "benchmark_report.md")


def cmd_events(args):
    people, log = events_mod.validate(events_mod.load(args.files or [events_mod.DEFAULT_DATASET]))
    res = events_mod.run(people, step_days=args.step)
    text = events_mod.report_text(res, log)
    print(text)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump({"result": res, "data_checks": log}, f, indent=2)
        print(f"JSON written: {args.json}")
    return res


def cmd_all(args):
    audit_res = cmd_audit(args)
    cmd_blind(args)
    eval_res = cmd_evaluate(args)
    _write_report(audit_res, eval_res, args.out or "benchmark_report.md")


def main():
    ap = argparse.ArgumentParser(description="Blind validation & benchmarking for the Kundali engine.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("audit").set_defaults(fn=cmd_audit)
    sub.add_parser("baseline").set_defaults(fn=cmd_baseline)
    b = sub.add_parser("blind"); b.add_argument("--ids", default=""); b.set_defaults(fn=cmd_blind)
    sub.add_parser("evaluate").set_defaults(fn=cmd_evaluate)
    r = sub.add_parser("report"); r.add_argument("-o", "--out"); r.set_defaults(fn=cmd_report)
    e = sub.add_parser("events", help="score timing and promise rules against dated life events")
    e.add_argument("files", nargs="*", help="people JSON files (default: tests/famous_events.json)")
    e.add_argument("--step", type=int, default=14, help="days between lifetime samples for the chance rate")
    e.add_argument("--json", help="also write the result as JSON")
    e.set_defaults(fn=cmd_events)
    a = sub.add_parser("all"); a.add_argument("-o", "--out"); a.add_argument("--ids", default=""); a.set_defaults(fn=cmd_all)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
