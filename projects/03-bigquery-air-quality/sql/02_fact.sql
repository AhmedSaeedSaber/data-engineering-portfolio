-- Fact table, one row per station per local hour.
--
-- No PARTITION BY here on purpose. In the sandbox a partitioned table gets a
-- 60 day partition expiry, the sandbox refuses anything longer, and it drops
-- the older partitions without saying so: the first build of this table kept
-- 985 rows out of 8,760 and every query on it was wrong. Clustering by
-- local_date and station_sk keeps the scans cheap without the expiry.
--
-- In a project with billing on, add
--   PARTITION BY local_date OPTIONS (partition_expiration_days = 3650)
-- and the query below does not change.
CREATE OR REPLACE TABLE aq_dw.fact_hourly_air_quality
CLUSTER BY local_date, station_sk AS
WITH hourly AS (
  SELECT
    DATETIME(observed_at_utc, 'Africa/Cairo') AS local_ts,
    DATE(DATETIME(observed_at_utc, 'Africa/Cairo')) AS local_date,
    EXTRACT(HOUR FROM DATETIME(observed_at_utc, 'Africa/Cairo')) AS hour_of_day,
    pm2_5, pm10, no2, o3, so2, co, dust, european_aqi, us_aqi
  FROM aq_raw.raw_hourly_air_quality
  WHERE DATE(DATETIME(observed_at_utc, 'Africa/Cairo')) BETWEEN '2025-12-01' AND '2026-11-30'
)
SELECT
  CAST(FORMAT_DATE('%Y%m%d', h.local_date) AS INT64) AS date_key,
  h.local_date,
  h.local_ts,
  h.hour_of_day,
  s.station_sk,
  b.aqi_band_sk,
  h.pm2_5, h.pm10, h.no2, h.o3, h.so2, h.co, h.dust, h.european_aqi, h.us_aqi,
  h.dust >= 50 AS is_dust_hour,
  h.pm2_5 > 15 AS is_pm25_over_guideline_hour
FROM hourly AS h
JOIN aq_dw.dim_station AS s
  ON h.local_date BETWEEN s.valid_from AND s.valid_to
JOIN aq_dw.dim_aqi_band AS b
  ON h.european_aqi BETWEEN b.band_min AND b.band_max;
