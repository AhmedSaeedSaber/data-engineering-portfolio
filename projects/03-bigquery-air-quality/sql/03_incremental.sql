-- Incremental load.
--
-- The new extract (data/raw/air_quality_hourly_inc.csv) runs from 2026-11-20
-- to 2026-12-20 and overlaps the fact table by eleven days. The load takes the
-- watermark from the fact table and keeps only the hours after it, so the
-- overlap is dropped rather than deduplicated later.
--
-- Without DML there is no MERGE, so the swap is a CTAS: build the slice, build
-- the union, replace the table, drop the working tables. On a paid project the
-- whole middle section would be one MERGE keyed on local_ts.

-- 1. Stage the new hours, in local time, above the watermark.
CREATE OR REPLACE TABLE aq_dw.stg_hourly_inc AS
WITH wm AS (SELECT MAX(local_ts) AS last_ts FROM aq_dw.fact_hourly_air_quality)
SELECT
  DATETIME(CAST(observed_at_utc AS TIMESTAMP), 'Africa/Cairo') AS local_ts,
  DATE(DATETIME(CAST(observed_at_utc AS TIMESTAMP), 'Africa/Cairo')) AS local_date,
  EXTRACT(HOUR FROM DATETIME(CAST(observed_at_utc AS TIMESTAMP), 'Africa/Cairo')) AS hour_of_day,
  pm2_5, pm10, no2, o3, so2, co, dust, european_aqi, us_aqi
FROM aq_raw.raw_hourly_air_quality_inc, wm
WHERE DATETIME(CAST(observed_at_utc AS TIMESTAMP), 'Africa/Cairo') > wm.last_ts;

-- 2. Add the keys the same way 02_fact.sql does.
CREATE OR REPLACE TABLE aq_dw.fact_hourly_inc AS
SELECT
  CAST(FORMAT_DATE('%Y%m%d', h.local_date) AS INT64) AS date_key,
  h.local_date, h.local_ts, h.hour_of_day,
  s.station_sk, b.aqi_band_sk,
  h.pm2_5, h.pm10, h.no2, h.o3, h.so2, h.co, h.dust, h.european_aqi, h.us_aqi,
  h.dust >= 50 AS is_dust_hour,
  h.pm2_5 > 15 AS is_pm25_over_guideline_hour
FROM aq_dw.stg_hourly_inc AS h
JOIN aq_dw.dim_station AS s ON h.local_date BETWEEN s.valid_from AND s.valid_to
JOIN aq_dw.dim_aqi_band AS b ON h.european_aqi BETWEEN b.band_min AND b.band_max;

-- 3. Union and swap. The clustering has to be repeated: BigQuery will not
-- replace a clustered table with an unclustered one.
CREATE OR REPLACE TABLE aq_dw.fact_merged AS
SELECT * FROM aq_dw.fact_hourly_air_quality
UNION ALL
SELECT * FROM aq_dw.fact_hourly_inc;

CREATE OR REPLACE TABLE aq_dw.fact_hourly_air_quality
CLUSTER BY local_date, station_sk AS
SELECT * FROM aq_dw.fact_merged;

DROP TABLE aq_dw.fact_merged;
DROP TABLE aq_dw.fact_hourly_inc;
DROP TABLE aq_dw.stg_hourly_inc;

-- 4. Check the load: the base window must not move.
SELECT 'fact rows' AS check_name, CAST(COUNT(*) AS STRING) AS value FROM aq_dw.fact_hourly_air_quality
UNION ALL SELECT 'local days', CAST(COUNT(DISTINCT local_date) AS STRING) FROM aq_dw.fact_hourly_air_quality
UNION ALL SELECT 'last local_ts', CAST(MAX(local_ts) AS STRING) FROM aq_dw.fact_hourly_air_quality
UNION ALL SELECT 'base window rows', CAST(COUNTIF(local_date BETWEEN '2025-12-01' AND '2026-11-30') AS STRING) FROM aq_dw.fact_hourly_air_quality
UNION ALL SELECT 'base window mean PM2.5', CAST(ROUND(AVG(IF(local_date BETWEEN '2025-12-01' AND '2026-11-30', pm2_5, NULL)), 6) AS STRING) FROM aq_dw.fact_hourly_air_quality
ORDER BY check_name;
