-- What the build actually cost. Run after dbt build, as a role that can read ACCOUNT_USAGE.
-- Warehouse metering is per warehouse per hour; query history gives the per-statement view.

select
  warehouse_name,
  start_time::date as usage_date,
  round(sum(credits_used), 6) as credits,
  round(sum(credits_used) * 3.00, 4) as dollars_at_list_price
from snowflake.account_usage.warehouse_metering_history
where warehouse_name = 'TRANSFORM_WH'
  and start_time >= dateadd('day', -30, current_timestamp())
group by 1, 2
order by 2 desc;

select
  query_type,
  count(*) as statements,
  round(sum(total_elapsed_time) / 1000.0, 1) as seconds,
  round(avg(partitions_scanned), 0) as avg_partitions_scanned,
  round(avg(bytes_spilled_to_local_storage), 0) as avg_local_spill_bytes
from snowflake.account_usage.query_history
where warehouse_name = 'TRANSFORM_WH'
  and start_time >= dateadd('day', -30, current_timestamp())
group by 1
order by 3 desc;
