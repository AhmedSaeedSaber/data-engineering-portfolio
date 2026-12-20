# Air quality: hourly station data in BigQuery, reported in Looker Studio

Alexandria's air is bad for a few months a year and the reason changes with the
season. In spring it is dust blowing in from the desert, in winter it is the
traffic and the heating sitting under a stable layer. I wanted a warehouse that
answers two questions from an hourly station feed: how much of the year sits
above the WHO 24 hour guideline for PM2.5, and how much of that is dust rather
than the city.

The data is public. It comes from Open-Meteo's air quality API, which serves CAMS
model output for the grid cell Alexandria sits in, at 31.2N 29.9E. These are
model values for that cell, not readings from a physical station, and the station
name and zone names in the warehouse are labels I chose. Two extracts were
fetched, on 19 and 20 December 2026, and both are committed under \`data/raw/\` with
the request URL, the row count and the SHA-256 of the response in \`manifest.json\`.
The licence is CC BY 4.0, with the attribution Open-Meteo asks for recorded in the
same file. Nothing here is employer data.

## The shape

One fact table and three dimensions.

\`aq_dw.fact_hourly_air_quality\` is one row per station per local hour. It carries
the six pollutant readings, the European AQI, a dust flag and a flag for the PM2.5
guideline, and it joins to the dimensions on surrogate keys.

\`aq_dw.dim_date\` is the calendar. \`aq_dw.dim_aqi_band\` turns the AQI index into
six bands so the report can group by band instead of carrying the number into
every chart. \`aq_dw.dim_station\` is the one with history in it: the grid cell was
re-labelled on 2026-06-01, so \`ALX-01\` has two rows, \`station_sk\` 1 and 2, with
\`valid_from\` and \`valid_to\`. The fact table joins on the date range rather than
on the station id, which means the hours before June point at the old zone and
the hours after point at the new one. The 8,760 hours split 4,367 and 4,393 across the two
versions, which is 182 days less one hour for the April clock change and 183 days
plus one hour for October.

Timestamps arrive in UTC and everything downstream is Africa/Cairo, because the
guideline is a daily average and the day has to be the local one. Getting that
wrong moves hours between days and changes the breach count.

## What the numbers say

Window: 2025-12-01 to 2026-11-30 local, 8,760 hours, 365 days.

| Check | Value |
|---|---|
| Mean PM2.5 | 15.653196 µg/m³ |
| Mean PM10 | 33.551107 µg/m³ |
| Hours over the PM2.5 guideline (15) | 2,836 (32.4% of the year) |
| Days over the guideline, daily mean | 120 |
| Days over the PM10 guideline (45), daily mean | 50 |
| Dust hours (dust ≥ 50) | 561 |
| Days with at least one dust hour | 45 |
| Dust episodes | 41 |
| Longest episode | 60 hours |
| Worst day | 2026-01-07 |

Two things worth saying about those numbers instead of letting them flatter the
project. The guideline is written for a 24 hour average, so 120 days is the
honest count; if you count any single hour over 15 you get 225 days, which sounds
worse and means less. And the dust episodes are not evenly spread: 22 of the 41
run six hours or longer and nine are a single hour, so an average episode length
of 13.7 hours hides two different weather patterns. The worst month is January
2026 with 362 hours over the guideline, and the worst hour of the day is 10:00.

\`sql/04_analysis.sql\` holds both queries. The episode one numbers consecutive
dust hours by taking a running sum of the non-dust hours and grouping on it,
which is the cheapest way to group consecutive rows in BigQuery.

## The incremental load

\`data/raw/air_quality_hourly_inc.csv\` is a second extract covering 2026-11-20 to
2026-12-20, so it overlaps the fact table by eleven days on purpose. The load in
\`sql/03_incremental.sql\` takes the watermark from the fact table, keeps only the
hours after it, and swaps the table.

Run against the real table it added 482 hours and took the fact table to 9,242
rows over 386 days, with the last local hour at 2026-12-21 01:00. The base window
did not move: 8,760 rows and a mean of 15.653196 before and after, which is the
check that matters for an incremental load.

## What the free tier would not let me do

Everything ran in the BigQuery sandbox on project \`alexandria-air-quality\`, with
no billing account attached and no card. Three things followed from that, and I
would rather write them down than leave the repo looking cleaner than it was.

**No DML.** The sandbox refuses \`INSERT\`, \`MERGE\` and \`UPDATE\` with "DML queries
are not allowed in the free tier". So the SCD2 dimension is built as a \`CREATE OR
REPLACE ... AS SELECT\` over literal rows rather than an insert, and the
incremental path is a CTAS union rather than a \`MERGE\`. The design is the same;
the statement that implements it is different, and on a paid project the middle
of \`03_incremental.sql\` collapses into one MERGE keyed on \`local_ts\`.

**Partition expiry is capped at 60 days.** This one cost me an afternoon. The
first build of the fact table was \`PARTITION BY local_date\` with no expiry set,
which in the sandbox means the default 60 day expiry, and the sandbox then
dropped every partition older than that without an error. The table ended up
holding 985 of 8,760 rows and every query on it was wrong in a way that looked
plausible. Asking for a longer expiry is refused: "Partition expiration time must
be less than 60 days while in sandbox mode." The same SELECT without the DDL
returns all 8,760 rows, so the query was never the problem. The fact table is now
clustered on \`local_date, station_sk\` and not partitioned, and
\`sql/02_fact.sql\` says where the partition clause goes when billing is on.

**No scheduled queries.** The daily refresh in a real project is a scheduled
query writing the new hours into the fact table. The sandbox has no scheduler
without billing, so the incremental load is a script I ran by hand.

## The Looker Studio report

![Page one of the air quality report](docs/page-one.png)

The report reads the warehouse through a BigQuery connector on the sandbox
project. Page one carries a scorecard for days over the guideline (120), a
scorecard for dust days (45), a table of dust hours by AQI band and a time series
of dust hours by local date. The date, band and dust calculations are fields in
the data source, not in the chart, so the same definitions follow any page added
later.

The picture is a snapshot of the BigQuery run at commit dce3015, not a live
canvas. The canvas itself is private, and it stays that way: this Google account
could not create a public link for it, because the share dialog returns an
unknown error on save, and it does the same on an empty report with no data
source, so it is the account and not the report. Everything behind the picture
is in `sql/` and you can rebuild the same numbers from `data/raw/`.

One honest gap: the sheet feeding the first draft of the report returns a mean
PM2.5 of 15.6549 where the warehouse says 15.653196. I have not reconciled the
two, so there is no mean headline on the canvas. The counts above come from
BigQuery and match `docs/validation.json`.

## What I would change in a real project

Partition the fact table on \`local_date\` with a three year expiry and let the
clustering do the rest. Replace the CTAS swaps with MERGE, keep the station
dimension as a real SCD2 loaded by the same job that loads the fact, and put the
incremental load behind a scheduled query with the watermark written to a control
table so a failed run can be restarted. None of that changes the model.

## Files

- \`sql/01_dimensions.sql\`, \`sql/02_fact.sql\`: the schema and the base load.
- \`sql/03_incremental.sql\`: the watermark load and the swap.
- \`sql/04_analysis.sql\`: the two questions, plus the hour of day profile.
- \`docs/run-log.md\`: the order things ran in, the row counts, the two errors.
- \`docs/validation.json\`: the independent check of the same extract against the
 CSV, run in Python, with every metric matching.
- \`data/raw/\`: the two extracts and the manifest with their checksums.
