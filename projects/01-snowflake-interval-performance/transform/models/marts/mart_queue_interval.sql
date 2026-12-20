{{ config(materialized = 'table') }}

{% if target.type == 'snowflake' %}
{{ config(cluster_by = ['local_date']) }}
{% endif %}

with facts as (

    select * from {{ ref('fct_interval_performance') }}

),

rollup as (

    select
        interval_start_utc,
        local_date,
        local_hour,
        queue,
        count(distinct agent_id)                          as agents_staffed,
        max(required_agents)                              as required_agents,
        max(forecast_contacts)                            as forecast_contacts,
        sum(login_seconds)                                as login_seconds,
        sum(talk_seconds + hold_seconds + acw_seconds)    as handled_seconds,
        sum(calls_handled)                                as calls_handled,
        round(sum(talk_seconds + hold_seconds + acw_seconds) / nullif(sum(login_seconds), 0) * 100, 2) as occupancy_pct
    from facts
    group by 1, 2, 3, 4

)

select
    interval_start_utc,
    local_date,
    local_hour,
    queue,
    agents_staffed,
    required_agents,
    agents_staffed - required_agents          as staffing_gap,
    forecast_contacts,
    calls_handled,
    round(calls_handled / nullif(agents_staffed, 0), 1) as calls_per_agent,
    occupancy_pct
from rollup
