# Running this on Databricks

The job file is the same one in `jobs/reconcile.py`. What changes on Databricks is where the files live and
what happens at the end.

1. Sign up for Databricks Free Edition. It is free, serverless only, and quota limited. Nothing to pay.
2. Create a workspace folder, upload the three `.csv.gz` files from `data/raw` into a volume, and the job file.
3. Create a job with one Python task pointing at `jobs/reconcile.py`, with parameters
   `--raw-dir /Volumes/workspace/default/payroll --out-dir /Volumes/workspace/default/payroll/output --delta`.
4. Run it. The variance table lands in `payroll_variance` as Delta and can be merged again on the next run
   without duplicating rows.

Status: written, not yet run. I will replace this paragraph with the run id and the row counts once it has.
