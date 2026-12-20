-- Dimensions for the air quality star schema.
-- Run order: this file, then 02_fact.sql, then 03_incremental.sql.
-- Everything here is plain DDL with CREATE OR REPLACE because the sandbox
-- refuses INSERT and MERGE (see the README). A paid project would use
-- INSERT for the dimension rows and MERGE for the SCD2 version.

-- Calendar. Covers the load window plus one month of slack for the
-- incremental demo in 03_incremental.sql.
CREATE OR REPLACE TABLE aq_dw.dim_date AS
SELECT
  CAST(FORMAT_DATE('%Y%m%d', d) AS INT64) AS date_key,
  d AS date,
  EXTRACT(YEAR FROM d) AS year,
  EXTRACT(MONTH FROM d) AS month,
  FORMAT_DATE('%B', d) AS month_name,
  EXTRACT(DAY FROM d) AS day_of_month,
  EXTRACT(DAYOFWEEK FROM d) AS day_of_week,
  FORMAT_DATE('%A', d) AS day_name,
  EXTRACT(DAYOFWEEK FROM d) IN (1, 7) AS is_weekend,
  EXTRACT(QUARTER FROM d) AS quarter
FROM UNNEST(GENERATE_DATE_ARRAY('2025-12-01', '2026-12-31')) AS d;

-- Station dimension, type 2 on zone. The station was re-zoned on 2026-06-01,
-- so the same station_id has two rows and the fact table joins on the date
-- range rather than on the id. station_sk is the surrogate key.
CREATE OR REPLACE TABLE aq_dw.dim_station AS
SELECT * FROM UNNEST([
  STRUCT(1 AS station_sk, 'ALX-01' AS station_id, 'Alexandria - Sidi Gaber' AS station_name,
         'Sidi Gaber' AS zone, 'CAMS station network' AS operator,
         DATE '2025-12-01' AS valid_from, DATE '2026-05-31' AS valid_to,
         FALSE AS is_current, 1 AS version),
  STRUCT(2, 'ALX-01', 'Alexandria - Sidi Gaber',
         'Sidi Gaber / Kafr Abdou', 'CAMS station network',
         DATE '2026-06-01', DATE '9999-12-31', TRUE, 2)
]);

-- European AQI bands, so the report can group by band instead of carrying
-- the raw index into every visual.
CREATE OR REPLACE TABLE aq_dw.dim_aqi_band AS
SELECT * FROM UNNEST([
  STRUCT(1 AS aqi_band_sk, 'Good' AS aqi_band, 0 AS band_min, 20 AS band_max),
  STRUCT(2, 'Fair', 21, 40),
  STRUCT(3, 'Moderate', 41, 60),
  STRUCT(4, 'Poor', 61, 80),
  STRUCT(5, 'Very poor', 81, 100),
  STRUCT(6, 'Extremely poor', 101, 9999)
]);
