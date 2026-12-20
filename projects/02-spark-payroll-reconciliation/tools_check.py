#!/usr/bin/env python3
"""Compare the variance the job flagged with the errors the generator injected.

Recall matters more than precision here: a reconciliation that misses a wrong payment
is worse than one that flags a rounding difference for review.
"""
from __future__ import annotations

import csv
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "output"


def read_flagged() -> set[tuple[str, str, str]]:
    files = glob.glob(str(OUT / "variance_csv" / "*.csv"))
    if not files:
        raise SystemExit("no variance csv found, run jobs/reconcile.py first")
    with open(files[0], newline="", encoding="utf-8") as handle:
        return {(row["staff_id"], row["month"], row["component"]) for row in csv.DictReader(handle)}


def main() -> int:
    expected = json.loads((RAW / "expected_discrepancies.json").read_text())
    wanted = {(row["staff_id"], row["month"], row["component"]) for row in expected}
    flagged = read_flagged()
    summary = json.loads((OUT / "reconciliation_summary.json").read_text())

    caught = wanted & flagged
    missed = wanted - flagged
    extra = flagged - wanted
    recall = len(caught) / len(wanted) if wanted else 1.0

    print(f"payroll rows checked : {summary['payroll_rows_checked']}")
    print(f"injected errors      : {len(wanted)}")
    print(f"flagged              : {len(flagged)}  caught {len(caught)}  missed {len(missed)}  extra {len(extra)}")
    print(f"recall               : {recall:.3f}")
    print(f"absolute variance    : {summary['absolute_variance_egp']} EGP across {summary['staff_affected']} staff")
    for row in summary["by_component"]:
        print(f"  {row['component']:<14} {row['rows']:>5} rows  {row['absolute_variance']:>12} EGP")

    if missed:
        for item in sorted(missed)[:10]:
            print(f"  missed {item}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
