#!/usr/bin/env python3
"""Generate the synthetic contact-centre extract this project models.

Ninety days of 15-minute intervals for 120 agents across three queues, plus the
staffing plan the operation is measured against. Seeded, so a clone regenerates
byte-identical files. No employer data is used or derived here.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import random
from datetime import date, datetime, timedelta
from pathlib import Path

SEED = 20261220
DAYS = 90
INTERVAL_MINUTES = 15
QUEUES = ("sales", "service", "retention")
TEAMS = ("alpha", "bravo", "charlie", "delta")
FIRST_NAMES = ("Nour", "Mariam", "Youssef", "Salma", "Omar", "Hana", "Karim", "Dina",
               "Tarek", "Aya", "Hassan", "Rana", "Bassel", "Nada", "Sherif", "Mona")
LAST_NAMES = ("Fahmy", "Ibrahim", "Saleh", "Adel", "Mansour", "Kamal", "Rashad", "Zaki")


def build_roster(rng: random.Random) -> list[dict]:
    roster = []
    for index in range(1, 121):
        queue = QUEUES[index % len(QUEUES)]
        roster.append(
            {
                "agent_id": f"A{index:03d}",
                "agent_name": f"{FIRST_NAMES[index % len(FIRST_NAMES)]} {LAST_NAMES[(index // 3) % len(LAST_NAMES)]}",
                "team": TEAMS[index % len(TEAMS)],
                "queue": queue,
                "hire_date": (date(2023, 1, 1) + timedelta(days=rng.randint(0, 900))).isoformat(),
                "contracted_hours_week": rng.choice([30, 35, 40, 40, 40]),
            }
        )
    return roster


def shift_for(agent_index: int, day: date) -> tuple[int, int] | None:
    """Return the scheduled (start_hour, hours) for an agent on a day, or None for a day off."""
    weekday = day.weekday()
    pattern = agent_index % 5
    working = (weekday + pattern) % 7 < 5
    if not working:
        return None
    start_hour = (7 + (agent_index % 4) * 2) if weekday < 5 else 9
    return start_hour, 8


def build_intervals(roster: list[dict], rng: random.Random) -> list[dict]:
    end_day = date(2026, 12, 19)
    rows = []
    for day_offset in range(DAYS):
        day = end_day - timedelta(days=DAYS - 1 - day_offset)
        for index, agent in enumerate(roster):
            shift = shift_for(index, day)
            if shift is None:
                continue
            start_hour, hours = shift
            start = datetime(day.year, day.month, day.day, start_hour)
            for slot in range(hours * 60 // INTERVAL_MINUTES):
                interval_start = start + timedelta(minutes=slot * INTERVAL_MINUTES)
                # adherence: most intervals match the plan, a tail drifts either way
                drift = rng.gauss(0, 1.6)
                scheduled = INTERVAL_MINUTES
                login = max(0, min(scheduled, int(round(scheduled + drift))))
                available = max(0, login - rng.choice([0, 0, 0, 0, 15]))
                occupancy = min(0.99, max(0.35, rng.gauss(0.82, 0.07)))
                # available, login and the rest are minutes here; the columns are seconds
                working = available * occupancy
                talking_min = working * rng.uniform(0.72, 0.86)
                hold_min = working * rng.uniform(0.08, 0.14)
                acw_min = max(0.0, working - talking_min - hold_min)
                idle_min = max(0.0, available - working)
                aux = max(0, login - available)
                talking = int(round(talking_min * 60))
                hold = int(round(hold_min * 60))
                acw = int(round(acw_min * 60))
                idle = int(round(idle_min * 60))
                rows.append(
                    {
                        "interval_start_utc": interval_start.strftime("%Y-%m-%d %H:%M:%S"),
                        "agent_id": agent["agent_id"],
                        "queue": agent["queue"],
                        "team": agent["team"],
                        "scheduled_seconds": scheduled * 60,
                        "login_seconds": login * 60,
                        "available_seconds": available * 60,
                        "talk_seconds": talking,
                        "hold_seconds": hold,
                        "acw_seconds": acw,
                        "idle_seconds": idle,
                        "aux_seconds": aux * 60,
                        "calls_handled": int(round(talking / rng.uniform(240, 330))) if talking else 0,
                    }
                )
    return rows


def build_plan(roster: list[dict], rng: random.Random) -> list[dict]:
    end_day = date(2026, 12, 19)
    rows = []
    for day_offset in range(DAYS):
        day = end_day - timedelta(days=DAYS - 1 - day_offset)
        weekday = day.weekday()
        for queue in QUEUES:
            for slot in range(96):
                hour = slot // 4
                # demand curve: morning and late-afternoon peaks, flat overnight
                if 8 <= hour < 12:
                    base = 26
                elif 16 <= hour < 20:
                    base = 24
                elif 12 <= hour < 16:
                    base = 18
                elif 6 <= hour < 8 or 20 <= hour < 22:
                    base = 9
                else:
                    base = 3
                if weekday >= 5:
                    base = int(base * 0.55)
                rows.append(
                    {
                        "plan_date": day.isoformat(),
                        "queue": queue,
                        "interval_start_utc": f"{day.isoformat()} {hour:02d}:{(slot % 4) * 15:02d}:00",
                        "required_agents": max(1, base + rng.randint(-2, 2)),
                        "forecast_contacts": max(1, int(base * rng.uniform(2.2, 3.1))),
                    }
                )
    return rows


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
    args = parser.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    roster = build_roster(rng)
    intervals = build_intervals(roster, rng)
    plan = build_plan(roster, rng)
    extracts = [
        write_csv(out / "agent_interval.csv.gz", intervals),
        write_csv(out / "staffing_plan.csv.gz", plan),
        write_csv(out / "agent_roster.csv.gz", roster),
    ]
    manifest = {
        "synthetic": True,
        "seed": SEED,
        "generated_for": "contact-centre interval performance",
        "interval_minutes": INTERVAL_MINUTES,
        "window": {"first_day": "2026-09-21", "last_day": "2026-12-19", "days": DAYS},
        "agents": len(roster),
        "extracts": extracts,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"agents": len(roster), "intervals": len(intervals), "plan_rows": len(plan)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
