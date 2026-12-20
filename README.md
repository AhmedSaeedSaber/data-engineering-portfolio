# Data engineering portfolio

Projects built on the platforms data teams actually run: Snowflake, Spark, BigQuery and Looker Studio.
Each one takes a problem I have solved at work in contact-centre operations, workforce management or
payroll, rebuilds it on a platform I want to be judged on, and shows the evidence rather than the diagram.

Projects 1 and 2 run on synthetic data: no employer data, no customer records, no real payroll, and the
generator for each is in its project folder. Project 3 runs on public Open-Meteo reanalysis for Alexandria,
committed as raw extracts with their request URLs and checksums. Neither kind of data comes from an employer.

Where each project stands: the payroll project has run locally and in CI, and its numbers come from that run.
The Snowflake project is written, parsed and checked but has not been run against a warehouse, because I do
not have an account yet. The air quality project ran end to end on the BigQuery sandbox and its numbers come
from that run. Nothing here claims a production run.

| Project | Question | Platform | Runs from a clone |
|---|---|---|---|
| [Interval performance](projects/01-snowflake-interval-performance/README.md) | Where does staffing miss the plan, and what does the miss cost per interval? | Snowflake, dbt | Needs a Snowflake trial |
| [Payroll reconciliation](projects/02-spark-payroll-reconciliation/README.md) | Does the payroll register tie back to timesheets for 2,000 staff, and where does the variance sit? | Spark, Delta Lake | Yes, with local PySpark |
| [Air quality](projects/03-bigquery-air-quality/README.md) | How much of the year sits above the PM2.5 guideline, and how much of that is dust? | BigQuery, Looker Studio | Yes, with a BigQuery sandbox project |

A fourth project on Tableau Public is optional and not built yet. Each project README says what it shows,
what it costs to run, and what I could not verify.
