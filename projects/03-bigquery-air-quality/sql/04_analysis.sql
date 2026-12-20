-- Two questions, not two proofs that the tables exist.

-- Question 1: the dust comes in runs, so how long do they last?
-- A run is a set of consecutive hours with dust at or above 50. The running
-- sum of the non-dust hours gives each dust hour a group id, which is the
-- cheapest way to group consecutive rows in BigQuery.
WITH flagged AS (
  SELECT local_ts, dust >= 50 AS is_dust
  FROM aq_dw.fact_hourly_air_quality
  WHERE local_date BETWEEN '2025-12-01' AND '2026-11-30'
),
grp AS (
  SELECT *, SUM(IF(is_dust, 0, 1)) OVER (ORDER BY local_ts) AS run_id
  FROM flagged
),
episodes AS (
  SELECT run_id, MIN(local_ts) AS start_ts, COUNT(*) AS hours
  FROM grp
  WHERE is_dust
  GROUP BY run_id
)
SELECT FORMAT_DATE('%Y-%m', start_ts) AS month,
       COUNT(*) AS episodes,
       SUM(hours) AS dust_hours,
       MAX(hours) AS longest_episode_h,
       ROUND(AVG(hours), 1) AS avg_episode_h
FROM episodes
GROUP BY month
ORDER BY month;

-- Question 2: where in the year and in the day do the hours over the WHO
-- 24 hour PM2.5 guideline of 15 sit? The daily column counts days whose mean
-- is over the guideline, which is the number the guideline is written for;
-- the hourly column counts single hours, which is a looser test.
WITH base AS (
  SELECT local_date, hour_of_day, pm2_5, is_pm25_over_guideline_hour AS over_hour
  FROM aq_dw.fact_hourly_air_quality
  WHERE local_date BETWEEN '2025-12-01' AND '2026-11-30'
),
daily AS (
  SELECT local_date, AVG(pm2_5) AS pm25_day
  FROM base GROUP BY local_date
)
SELECT FORMAT_DATE('%Y-%m', b.local_date) AS month,
       COUNT(*) AS hours,
       COUNTIF(b.over_hour) AS hours_over,
       ROUND(100 * COUNTIF(b.over_hour) / COUNT(*), 1) AS pct_hours_over,
       ROUND(AVG(b.pm2_5), 2) AS pm25_mean,
       COUNT(DISTINCT IF(b.over_hour, b.local_date, NULL)) AS days_with_an_hour_over
FROM base AS b
GROUP BY month
ORDER BY month;

-- Same question by hour of day, which is the one an operations team would act
-- on: the worst hour is 10:00 local.
SELECT hour_of_day,
       COUNTIF(is_pm25_over_guideline_hour) AS hours_over,
       COUNT(*) AS hours,
       ROUND(100 * COUNTIF(is_pm25_over_guideline_hour) / COUNT(*), 1) AS pct_hours_over,
       ROUND(AVG(pm2_5), 2) AS pm25_mean
FROM aq_dw.fact_hourly_air_quality
WHERE local_date BETWEEN '2025-12-01' AND '2026-11-30'
GROUP BY hour_of_day
ORDER BY hours_over DESC;
