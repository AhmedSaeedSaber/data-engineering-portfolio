#!/usr/bin/env python3
"""Generate a synthetic payroll register, its staff register and its timesheets.

Two thousand staff, six months, with a known set of errors injected into the register
so the reconciliation job can be measured against ground truth rather than eyeballed.
Seeded, so a clone regenerates identical files. No employer data is used here.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import random
from datetime import date
from pathlib import Path

SEED = 20261220
MONTHS = ("2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12")
STAFF = 2000
DEPARTMENTS = ("operations", "service", "sales", "support", "back-office")
GRADES = {"G1": 60.0, "G2": 75.0, "G3": 95.0, "G4": 120.0}
TRANSPORT_ALLOWANCE = 500.0
SOCIAL_INSURANCE_RATE = 0.11
TAX_RATE = 0.10
TAX_FREE_ALLOWANCE = 4000.0

ERROR_KINDS = (
    "overtime_not_paid",
    "wrong_grade_rate",
    "allowance_missing",
    "extra_deduction",
    "night_hours_not_paid",
)


def build_staff(rng: random.Random) -> list[dict]:
    rows = []
    for index in range(1, STAFF + 1):
        grade = rng.choices(list(GRADES), weights=[0.35, 0.35, 0.2, 0.1])[0]
        rows.append(
            {
                "staff_id": f"S{index:05d}",
                "department": DEPARTMENTS[index % len(DEPARTMENTS)],
                "grade": grade,
                "monthly_basic_hours": 176,
                "hire_date": date(2019, 1, 1).replace(
                    year=rng.randint(2019, 2025), month=rng.randint(1, 12), day=rng.randint(1, 28)
                ).isoformat(),
                "bank_ref": f"EG{rng.randint(10**9, 10**10 - 1)}",
            }
        )
    return rows


def build_month(staff: dict, month: str, rng: random.Random) -> tuple[dict, dict]:
    basic_hours = staff["monthly_basic_hours"]
    rate = GRADES[staff["grade"]]
    regular_hours = basic_hours - rng.choice([0, 0, 0, 8, 16])
    overtime_hours = rng.choice([0, 0, 0, 4, 8, 12, 20])
    night_hours = rng.choice([0, 0, 8, 16, 24, 32])
    timesheet = {
        "staff_id": staff["staff_id"],
        "month": month,
        "regular_hours": regular_hours,
        "overtime_hours": overtime_hours,
        "night_hours": night_hours,
        "leave_hours": basic_hours - regular_hours,
    }
    basic = round(regular_hours * rate, 2)
    overtime = round(overtime_hours * rate * 1.5, 2)
    night = round(night_hours * rate * 0.25, 2)
    allowances = TRANSPORT_ALLOWANCE
    gross = round(basic + overtime + night + allowances, 2)
    social = round(basic * SOCIAL_INSURANCE_RATE, 2)
    taxable = max(0.0, gross - TAX_FREE_ALLOWANCE)
    tax = round(taxable * TAX_RATE, 2)
    deductions = round(social + tax, 2)
    register = {
        "staff_id": staff["staff_id"],
        "month": month,
        "basic_pay": basic,
        "overtime_pay": overtime,
        "night_pay": night,
        "allowances": allowances,
        "gross_pay": gross,
        "deductions": deductions,
        "net_pay": round(gross - deductions, 2),
        "employer_cost": round(gross + social, 2),
    }
    return timesheet, register


def inject(error: str, register: dict, staff: dict, rng: random.Random) -> None:
    if error == "overtime_not_paid":
        register["overtime_pay"] = 0.0
    elif error == "wrong_grade_rate":
        rate = GRADES[staff["grade"]]
        wrong = rate * rng.choice([0.9, 1.1])
        factor = wrong / rate
        register["basic_pay"] = round(register["basic_pay"] * factor, 2)
    elif error == "allowance_missing":
        register["allowances"] = 0.0
    elif error == "extra_deduction":
        register["deductions"] = round(register["deductions"] + rng.choice([120.0, 250.0, 480.0]), 2)
    elif error == "night_hours_not_paid":
        register["night_pay"] = 0.0
    gross = round(
        register["basic_pay"] + register["overtime_pay"] + register["night_pay"] + register["allowances"], 2
    )
    register["gross_pay"] = gross
    register["net_pay"] = round(gross - register["deductions"], 2)
    register["employer_cost"] = round(gross + round(register["basic_pay"] * SOCIAL_INSURANCE_RATE, 2), 2)


def write_csv(path: Path, rows: list[dict]) -> dict:
    # mtime=0 keeps the gzip header fixed, so two runs produce byte-identical files
    # and the manifest checksum means something.
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", compresslevel=9, mtime=0) as compressed:
        with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    payload = buffer.getvalue()
    path.write_bytes(payload)
    return {"file": path.name, "rows": len(rows), "sha256": hashlib.sha256(payload).hexdigest()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default="data/raw")
    parser.add_argument("--error-rate", type=float, default=0.03)
    args = parser.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    staff = build_staff(rng)
    timesheets, registers, expected = [], [], []
    for member in staff:
        for month in MONTHS:
            timesheet, register = build_month(member, month, rng)
            timesheets.append(timesheet)
            if rng.random() < args.error_rate:
                kind = rng.choice(ERROR_KINDS)
                # an injected error only counts if the field it damages is non-zero
                if kind == "overtime_not_paid" and timesheet["overtime_hours"] == 0:
                    kind = "allowance_missing"
                if kind == "night_hours_not_paid" and timesheet["night_hours"] == 0:
                    kind = "extra_deduction"
                inject(kind, register, member, rng)
                expected.append(
                    {
                        "staff_id": member["staff_id"],
                        "month": month,
                        "error": kind,
                        "component": {
                            "overtime_not_paid": "overtime_pay",
                            "wrong_grade_rate": "basic_pay",
                            "allowance_missing": "allowances",
                            "extra_deduction": "deductions",
                            "night_hours_not_paid": "night_pay",
                        }[kind],
                    }
                )
            registers.append(register)
    extracts = [
        write_csv(out / "staff_register.csv.gz", staff),
        write_csv(out / "timesheets.csv.gz", timesheets),
        write_csv(out / "payroll_register.csv.gz", registers),
    ]
    (out / "expected_discrepancies.json").write_text(json.dumps(expected, indent=2) + "\n")
    manifest = {
        "synthetic": True,
        "seed": SEED,
        "months": list(MONTHS),
        "staff": len(staff),
        "payroll_rows": len(registers),
        "injected_errors": len(expected),
        "error_rate": args.error_rate,
        "extracts": extracts,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({k: manifest[k] for k in ("staff", "payroll_rows", "injected_errors")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
