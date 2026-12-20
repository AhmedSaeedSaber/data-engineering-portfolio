# Interval performance

A contact centre runs on 15 minute intervals. For each one: how many agents were scheduled, how many logged
in, how many were on a call, and how many the plan said were needed. This project models that and asks where
staffing misses the plan.

The data is synthetic. 90 days, 3 queues, 120 agents, 246,528 agent-interval rows, built by
`data/generate.py` from a fixed seed. No employer data is in it.

## What it does

`warehouse/load_duckdb.py` loads the generated files into a local DuckDB database. dbt then builds the
models: two staging views that convert UTC to Cairo time and work out occupancy and adherence per interval,
an incremental fact table keyed on interval and agent, and three marts. One mart compares staffed agents
with required agents for every queue interval, one keeps the three worst intervals per queue per day, and one
rolls each agent's day up into scheduled, login, talk and aux hours.

The same models compile for Snowflake. `sql/` holds the setup, the `COPY INTO` load, a cost query and a
zero-copy clone demo for anyone who has an account. I have not run them there, and the project runs on DuckDB.

## What the run found

`dbt build` passed 21 of 21 nodes: 2 views, 1 incremental model, 3 tables, 1 snapshot and 14 tests.

13,320 queue intervals across the 90 days. 7,372 of them, 55.4%, had fewer agents than the plan asked for.
The shortfall adds up to 71,589 agent intervals, which is 17,897 agent hours missing against the plan.

Occupancy averaged 65.7% and adherence 95.8%. 394,957 calls were handled. The worst single interval was
4 November 2026 at 10:00 local on the sales queue, 6 agents against 28 required, with occupancy at 84%.
The busiest hour was 13:00, at 66.2% occupancy across 678 understaffed intervals.

Those are the numbers in `docs/mart_numbers.json`, written by `tools/mart_numbers.py` against the built marts.

## How to run it

```bash
python data/generate.py --out-dir data/raw
python warehouse/load_duckdb.py
cd transform
cp profiles.yml.example profiles.yml
dbt build --profiles-dir .
cd .. && python tools/mart_numbers.py
```

`python tools/check_extract.py` checks the generated files against their manifest.

## Limits

No Snowflake warehouse was used. The SQL in `sql/` and the Snowflake half of `profiles.yml.example` are
written but unrun, so treat them as untested. Everything in the numbers above comes from the DuckDB build.

The data is synthetic, so the findings describe the generator, not a real operation. The plan asks for 26 to
28 agents at peak while the roster supplies 6 at a given hour, which is where the 55% understaffing comes
from. A real roster would not be shaped that way.

## A bug I kept

The first CI check ran the generator twice and compared checksums. It failed, because Python's gzip writes
the current time into the file header, so two runs of the same seed gave different bytes. The generators now
write with `mtime=0` and the check proves the files are reproducible. The failed run is still in the history.

