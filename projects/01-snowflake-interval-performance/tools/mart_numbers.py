#!/usr/bin/env python3
"""Pull the headline numbers out of the marts and write them to docs/mart_numbers.json."""
from __future__ import annotations

import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DATABASE = ROOT / "data/warehouse/contact_centre.duckdb"
OUT = ROOT / "docs/mart_numbers.json"


def main() -> int:
    con = duckdb.connect(str(DATABASE), read_only=True)
    facts = con.execute(
        """
        select count(*) as intervals,
               count(distinct local_date) as local_days,
               count(distinct agent_id) as agents,
               count(distinct queue) as queues,
               round(avg(occupancy_pct), 2) as avg_occupancy_pct,
               round(avg(adherence_pct), 2) as avg_adherence_pct,
               sum(calls_handled) as calls_handled
        from marts.fct_interval_performance
        """
    ).fetchone()
    queue = con.execute(
        """
        select count(*) as intervals,
               count(*) filter (where staffing_gap < 0) as understaffed_intervals,
               round(100.0 * count(*) filter (where staffing_gap < 0) / count(*), 2) as understaffed_pct,
               sum(greatest(-staffing_gap, 0)) as agent_interval_shortfall,
               round(sum(greatest(-staffing_gap, 0)) * 15 / 60.0, 1) as agent_hours_short,
               round(avg(occupancy_pct), 2) as avg_occupancy_pct
        from marts.mart_queue_interval
        """
    ).fetchone()
    by_queue = con.execute(
        """
        select queue,
               count(*) as intervals,
               count(*) filter (where staffing_gap < 0) as understaffed_intervals,
               sum(greatest(-staffing_gap, 0)) as agent_interval_shortfall,
               round(avg(occupancy_pct), 2) as avg_occupancy_pct
        from marts.mart_queue_interval
        group by queue
        order by understaffed_intervals desc
        """
    ).fetchall()
    worst = con.execute(
        """
        select local_date, queue, local_hour, agents_staffed, required_agents, staffing_gap, occupancy_pct
        from marts.mart_staffing_risk
        order by staffing_gap asc, occupancy_pct desc
        limit 5
        """
    ).fetchall()
    hourly = con.execute(
        """
        select local_hour,
               round(avg(occupancy_pct), 2) as avg_occupancy_pct,
               count(*) filter (where staffing_gap < 0) as understaffed_intervals
        from marts.mart_queue_interval
        group by local_hour
        order by avg_occupancy_pct desc
        limit 3
        """
    ).fetchall()
    agents = con.execute(
        """
        select count(*) as agent_days,
               round(avg(avg_adherence_pct), 2) as avg_adherence_pct,
               round(avg(avg_occupancy_pct), 2) as avg_occupancy_pct,
               sum(calls_handled) as calls_handled
        from marts.mart_agent_daily
        """
    ).fetchone()
    con.close()

    numbers = {
        "source": "dbt build on DuckDB, local run",
        "facts": {
            "intervals": facts[0],
            "local_days": facts[1],
            "agents": facts[2],
            "queues": facts[3],
            "avg_occupancy_pct": float(facts[4]),
            "avg_adherence_pct": float(facts[5]),
            "calls_handled": int(facts[6]),
        },
        "queue_intervals": {
            "intervals": queue[0],
            "understaffed_intervals": queue[1],
            "understaffed_pct": float(queue[2]),
            "agent_interval_shortfall": int(queue[3]),
            "agent_hours_short": float(queue[4]),
            "avg_occupancy_pct": float(queue[5]),
        },
        "by_queue": [
            {
                "queue": row[0],
                "intervals": row[1],
                "understaffed_intervals": row[2],
                "agent_interval_shortfall": int(row[3]),
                "avg_occupancy_pct": float(row[4]),
            }
            for row in by_queue
        ],
        "worst_intervals": [
            {
                "local_date": str(row[0]),
                "queue": row[1],
                "local_hour": int(row[2]),
                "agents_staffed": int(row[3]),
                "required_agents": int(row[4]),
                "staffing_gap": int(row[5]),
                "occupancy_pct": float(row[6]),
            }
            for row in worst
        ],
        "busiest_hours": [
            {"local_hour": int(row[0]), "avg_occupancy_pct": float(row[1]), "understaffed_intervals": int(row[2])}
            for row in hourly
        ],
        "agent_days": {
            "rows": agents[0],
            "avg_adherence_pct": float(agents[1]),
            "avg_occupancy_pct": float(agents[2]),
            "calls_handled": int(agents[3]),
        },
    }
    OUT.write_text(json.dumps(numbers, indent=2) + "\n")
    print(json.dumps(numbers, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
