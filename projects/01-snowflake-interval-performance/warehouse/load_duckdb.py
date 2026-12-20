#!/usr/bin/env python3
"""Load the generated extracts into a local DuckDB file, the way COPY INTO would in Snowflake."""
from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent

TABLES = {
    "agent_interval": {
        "interval_start_utc": "timestamp",
        "agent_id": "varchar",
        "queue": "varchar",
        "team": "varchar",
        "scheduled_seconds": "integer",
        "login_seconds": "integer",
        "available_seconds": "integer",
        "talk_seconds": "integer",
        "hold_seconds": "integer",
        "acw_seconds": "integer",
        "idle_seconds": "integer",
        "aux_seconds": "integer",
        "calls_handled": "integer",
    },
    "staffing_plan": {
        "plan_date": "date",
        "queue": "varchar",
        "interval_start_utc": "timestamp",
        "required_agents": "integer",
        "forecast_contacts": "integer",
    },
    "agent_roster": {
        "agent_id": "varchar",
        "agent_name": "varchar",
        "team": "varchar",
        "queue": "varchar",
        "hire_date": "date",
        "contracted_hours_week": "integer",
    },
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", default=str(ROOT / "data/raw"))
    parser.add_argument("--database", default=str(ROOT / "data/warehouse/contact_centre.duckdb"))
    args = parser.parse_args()

    raw = Path(args.raw_dir)
    database = Path(args.database)
    database.parent.mkdir(parents=True, exist_ok=True)
    if database.exists():
        database.unlink()

    con = duckdb.connect(str(database))
    con.execute("create schema if not exists raw")
    for table, columns in TABLES.items():
        path = raw / f"{table}.csv.gz"
        select = ", ".join(f"cast({name} as {kind}) as {name}" for name, kind in columns.items())
        column_map = ", ".join("'{}': '{}'".format(name, kind) for name, kind in columns.items())
        query = (
            f"create table raw.{table} as select {select} "
            f"from read_csv('{path}', header = true, auto_detect = false, columns = {{{column_map}}})"
        )
        con.execute(query)
        count = con.execute(f"select count(*) from raw.{table}").fetchone()[0]
        print(f"raw.{table}: {count} rows")
    con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
