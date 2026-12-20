{{ config(materialized = 'table') }}

{% if target.type == 'snowflake' %}
{{ config(cluster_by = ['local_date']) }}
{% endif %}

select
    local_date,
    agent_id,
    team,
    queue,
    count(*)                                          as intervals,
    round(sum(scheduled_seconds) / 3600.0, 2)         as scheduled_hours,
    round(sum(login_seconds) / 3600.0, 2)             as login_hours,
    round(sum(talk_seconds) / 3600.0, 2)              as talk_hours,
    round(sum(aux_seconds) / 3600.0, 2)               as aux_hours,
    sum(calls_handled)                                as calls_handled,
    round(avg(occupancy_pct), 2)                      as avg_occupancy_pct,
    round(avg(adherence_pct), 2)                      as avg_adherence_pct
from {{ ref('fct_interval_performance') }}
group by 1, 2, 3, 4
