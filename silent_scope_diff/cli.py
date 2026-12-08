from __future__ import annotations

import argparse
import csv
import os
from datetime import date

from .core import diff, load_events, render_markdown, trend


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="silent-scope-diff")
    p.add_argument("events", help="issue event log CSV")
    p.add_argument("--baseline", required=True, help="commitment date, YYYY-MM-DD")
    p.add_argument("--as-of", required=True, help="compare-to date, YYYY-MM-DD")
    p.add_argument("--ignore-actors", default="", help="comma-separated actors whose events are dropped (e.g. bots)")
    p.add_argument("--out", default="out")
    a = p.parse_args(argv)

    base, as_of = date.fromisoformat(a.baseline), date.fromisoformat(a.as_of)
    ign = {x.strip() for x in a.ignore_actors.split(",") if x.strip()}
    events = load_events(a.events)
    drift = diff(events, base, as_of, ign)
    os.makedirs(a.out, exist_ok=True)

    md = render_markdown(drift, base, as_of)
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(md)
    with open(os.path.join(a.out, "drift.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["epic", "baseline", "added", "re_estimated", "reopened", "sdi", "descoped",
                    "split_neutral", "moved_in", "moved_out"])
        for e in drift.values():
            w.writerow([e.epic, e.baseline_effort, e.added, e.re_estimated, e.reopened,
                        "" if e.sdi is None else f"{e.sdi:.4f}", e.descoped, e.split_neutral, e.moved_in, e.moved_out])
    with open(os.path.join(a.out, "trend.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "epic", "sdi"])
        for d, name, sdi in trend(events, base, as_of, ignore_actors=ign):
            w.writerow([d, name, "" if sdi is None else f"{sdi:.4f}"])
    print(md)
    try:
        from .plot import plot_drift
        plot_drift(drift, path=os.path.join(a.out, "drift.png"))
    except ImportError:
        print("matplotlib not installed: skipped drift.png")
    return 0

# Created by Avash Mohanty, 2026
