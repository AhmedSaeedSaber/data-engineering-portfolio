# Data engineering portfolio

Projects built on the platforms data teams actually run: Snowflake, Spark and Databricks, Microsoft Fabric,
Tableau. Each one takes a problem I have solved at work in contact-centre operations, workforce management or
payroll, rebuilds it on a platform I want to be judged on, and shows the evidence rather than the diagram.

All the data is synthetic. No employer data, no customer records, no real payroll. The generators are in each
project so anyone can rebuild the inputs from scratch.

Where each project stands: the payroll project has run locally and in CI, and its numbers come from that run.
The Snowflake project is written, parsed and checked but has not been run against a warehouse, because I do
not have an account yet. Nothing here claims a production run.

| Project | Question | Platform | Runs from a clone |
|---|---|---|---|
| [Interval performance](projects/01-snowflake-interval-performance/README.md) | Where does staffing miss the plan, and what does the miss cost per interval? | Snowflake, dbt | Needs a Snowflake trial |
| [Payroll reconciliation](projects/02-spark-payroll-reconciliation/README.md) | Does the payroll register tie back to timesheets for 2,000 staff, and where does the variance sit? | Spark, Delta Lake | Yes, with local PySpark |
| Workforce summary in Fabric | Can the same interval data live in OneLake and serve a Direct Lake report? | Microsoft Fabric | Needs a Fabric trial |
| Service level in Tableau | Which queues and hours miss service level, and what would it take to fix them? | Tableau Public | Yes, with Tableau Public Desktop |

Projects 3 and 4 are next. Each project README says what it proves, what it costs to run, and what I could
not verify.
