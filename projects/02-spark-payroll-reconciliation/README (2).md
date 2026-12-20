# Payroll reconciliation

Payroll for two thousand staff is a register that has to tie back to timesheets before anyone gets paid. This
recomputes every pay component from the timesheet and the grade rate, compares it with the register, and
reports where they disagree.

The data is synthetic: 2,000 staff, 6 months, 12,000 payroll rows, built by `data/generate.py` from a fixed
seed. The generator also plants a known set of errors and writes them to `expected_discrepancies.json`, so the
job can be scored against the truth instead of against my own reading of the output.

`jobs/reconcile.py` reads the staff register, the timesheets and the payroll register, works out expected basic
pay, overtime, night pay, allowances and deductions in Spark, and flags any component more than one pound away
from the register. It writes a variance table plus a summary by component and by department. With `--delta` it
merges that table into a Delta table, which is the part that only runs on Databricks.

## What the run found

Twelve thousand payroll rows checked, 388 flagged. All 388 planted errors were caught and nothing else was
flagged: recall 1.000, precision 1.000.

| Component | Rows | Absolute variance |
|---|---|---|
| Basic pay | 80 | 107,372 EGP |
| Overtime | 40 | 61,620 EGP |
| Allowances | 107 | 53,500 EGP |
| Deductions | 113 | 33,550 EGP |
| Night pay | 48 | 19,100 EGP |

That is 275,142 EGP of absolute variance across 358 staff. Every one of those rows is an error I planted, so
the figure measures the job, not a real payroll. The shape is the interesting part: basic pay errors carry the
most money, allowance errors are the most numerous.

## How to run it

```bash
python data/generate.py --out-dir data/raw
pip install pyspark==3.5.*
python jobs/reconcile.py --raw-dir data/raw --out-dir output
python tools_check.py
```

`tools_check.py` compares what the job flagged with what the generator planted.

## Limits

The Delta merge and the Databricks run are written but have not been executed, so that half is untested. The
local Spark run and the numbers above are real.

One trap worth knowing, because it caught me: Spark's `inferSchema` reads `2026-07` as a date, which broke the
join and made every row look wrong. The job reads text and casts on purpose now.

