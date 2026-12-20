{{ config(
    materialized = 'incremental',
    unique_key = ['interval_start_utc', 'agent_id'],
    incremental_strategy = 'merge',
    cluster_by = ['local_date'],
    on_schema_change = 'append_new_columns'
) }}

with intervals as (

    select * from {{ ref('stg_agent_interval') }}

    {% if is_incremental() %}
    -- rebuild the last three days so a late extract corrects itself
    where interval_start_utc >= (
        select dateadd('day', -3, max(interval_start_utc)) from {{ this }}
    )
    {% endif %}

),

plan as (

    select * from {{ ref('stg_staffing_plan') }}

)

select
    i.interval_start_utc,
    i.interval_end_utc,
    i.local_date,
    i.local_hour,
    i.agent_id,
    i.queue,
    i.team,
    i.scheduled_seconds,
    i.login_seconds,
    i.available_seconds,
    i.talk_seconds,
    i.hold_seconds,
    i.acw_seconds,
    i.idle_seconds,
    i.aux_seconds,
    i.calls_handled,
    i.occupancy_pct,
    i.adherence_pct,
    p.required_agents,
    p.forecast_contacts
from intervals i
left join plan p
    on p.interval_start_utc = i.interval_start_utc
   and p.queue = i.queue
