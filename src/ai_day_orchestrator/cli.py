"""Command line entry point for the orchestrator MVP."""
from __future__ import annotations
import argparse
import datetime as dt
import json
import os
import sys

from .orchestrator import run_pipeline


def main(argv=None):
    ap = argparse.ArgumentParser(description="AI Day Orchestrator, plan a tool routed day")
    ap.add_argument("--config", required=True, help="path to a projects JSON config")
    ap.add_argument("--date", default=None, help="plan date YYYY-MM-DD, default tomorrow")
    ap.add_argument("--out", default="build", help="output directory")
    ap.add_argument("--calendar-id", default="primary", help="calendar id for the event spec")
    ap.add_argument("--push", action="store_true",
                    help="post events live to Google Calendar, needs GOOGLE_CALENDAR_TOKEN")
    args = ap.parse_args(argv)

    with open(args.config, encoding="utf-8") as fh:
        config = json.load(fh)

    date = args.date or (dt.date.today() + dt.timedelta(days=1)).isoformat()
    report = run_pipeline(config, out_dir=args.out, date=date,
                          calendar_id=args.calendar_id, push=args.push)

    s = report["summary"]
    print(f"\nAI Day Orchestrator, plan for {date}")
    print("=" * 52)
    print(f"day tokens {s['day_tokens_k']}k  cost {s['day_c_eff_eur']} EUR  "
          f"WACC {s['token_wacc']}  TER {s['day_ter']}  RoTS {s['day_rots']}x")
    print("\nday plan")
    for a in report["agents"]:
        if a["agent"].startswith("Scheduler"):
            for sl in a["slots"]:
                print(f"  {sl['start']}-{sl['end']}  blk{sl['block_id']} {sl['window']}  "
                      f"{sl['project_id']:5} {sl['tool']:16} {sl['tokens_k']:>5.0f}k  {sl['kind']}")
            if a["deferred"]:
                print(f"  deferred: {a['deferred']}   batched: {a['shaved']}")
    print("\ncalendar check")
    for a in report["agents"]:
        if a["agent"] == "Calendar Check":
            for c in a["checks"]:
                print(f"  [{'PASS' if c['ok'] else 'FAIL'}] {c['name']}: {c['detail']}")
            print(f"  overall: {'PASS' if a['passed'] else 'FAIL'}")
    for a in report["agents"]:
        if a["agent"] == "Calendar Planner" and "push" in a:
            p = a["push"]
            if p.get("dry_run"):
                print(f"\ncalendar push: dry run, {p.get('reason')}")
            else:
                print(f"\ncalendar push: posted {p['pushed']} events, errors {len(p.get('errors', []))}")
    print(f"\nartefacts written to {os.path.abspath(args.out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
