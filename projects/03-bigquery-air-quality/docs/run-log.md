# Run log

Project `alexandria-air-quality`, BigQuery sandbox, region US, no billing account
attached. Console work only: no service account, no `bq` CLI, no key file.

## Order

1. `aq_raw.raw_hourly_air_quality` created by uploading
   `data/raw/air_quality_hourly.csv` through the console, schema auto detected.
   8,784 rows landed, 8,760 of them inside the local window.
2. `sql/01_dimensions.sql`: `dim_date` 396 rows, `dim_station` 2 rows,
   `dim_aqi_band` 6 rows.
3. `sql/02_fact.sql`: `fact_hourly_air_quality`, 8,760 rows, 365 local days,
   clustered on `local_date, station_sk`.
4. `sql/03_incremental.sql` after uploading
   `data/raw/air_quality_hourly_inc.csv` (744 rows) as
   `aq_raw.raw_hourly_air_quality_inc`.
5. `sql/04_analysis.sql`.

## Numbers after step 3

| Check | Value |
|---|---|
| fact rows | 8,760 |
| local days | 365 |
| mean PM2.5 | 15.653196 |
| mean PM10 | 33.551107 |
| hours over PM2.5 guideline | 2,836 |
| days over guideline (daily mean) | 120 |
| days with any hour over | 225 |
| dust hours | 561 |
| dust days | 45 |
| dust episodes | 41 |
| avg episode length | 13.7 h |
| longest episode | 60 h |
| episodes of one hour | 9 |
| episodes of six hours or more | 22 |
| worst month by hours over | 2026-01, 362 hours |
| worst hour of day | 10:00 |
| station versions used | 2 (4,367 and 4,393 hours) |

The same metrics recomputed in Python straight from the CSV are in
`docs/validation.json` and every one of them matches. That file was written for
the earlier local build of this extract; the numbers did not change when the
warehouse moved to BigQuery, which is the point of keeping it.

## Numbers after step 4

| Check | Before | After |
|---|---|---|
| fact rows | 8,760 | 9,242 |
| local days | 365 | 386 |
| last local hour | 2026-11-30 23:00 | 2026-12-21 01:00 |
| base window rows | 8,760 | 8,760 |
| base window mean PM2.5 | 15.653196 | 15.653196 |

482 hours added. The increment file runs to 2026-12-20 23:00 UTC, which is
2026-12-21 01:00 local, and the 264 hours of overlap with the fact table were
dropped by the watermark rather than by a later dedupe.

## Two errors worth keeping

**The 985 row fact table.** The first build was partitioned on `local_date` with
no expiry. The sandbox applies a 60 day default expiry to partitioned tables and
then drops the older partitions silently, so the table held 985 rows and every
query on it returned a wrong but plausible answer. Confirmed by running the
identical SELECT without the DDL, which returned all 8,760 rows. Setting a longer
expiry is refused with "Partition expiration time must be less than 60 days while
in sandbox mode", and every later DDL on that table failed with the same message,
including `DROP TABLE`, so the table had to be deleted from the console. The
rebuild is clustered and unpartitioned.

**Replacing a clustered table.** `CREATE OR REPLACE TABLE ... AS SELECT` on a
table that is clustered fails with "Cannot replace a table with a different
partitioning spec ... New partitioning spec is none and existing is
clustering(local_date,station_sk)". The clustering has to be repeated on the
replace, which is why `03_incremental.sql` spells it out twice.

## Not run

- No scheduled query, no Cloud Scheduler, no orchestration. The incremental load
  was executed by hand from the console.
- No `MERGE` anywhere, because the sandbox refuses DML.
- No partitioning on the fact table, for the reason above.
- The Looker Studio report was built against this project, but its refresh is
  manual and its mean PM2.5 does not yet agree with the warehouse.
