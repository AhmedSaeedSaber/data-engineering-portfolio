-- The three intervals per queue per day where the gap between staffed and required
-- hurts most. QUALIFY does the ranking without a subquery.
{{ config(materialized = 'table') }}

select
    local_date,
    queue,
    interval_start_utc,
    local_hour,
    agents_staffed,
    required_agents,
    staffing_gap,
    occupancy_pct,
    calls_handled
from {{ ref('mart_queue_interval') }}
where staffing_gap < 0
qualify row_number() over (
    partition by local_date, queue
    order by staffing_gap asc, occupancy_pct desc
) <= 3
