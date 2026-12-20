{% snapshot agent_roster_snapshot %}

{{
    config(
        target_schema = 'marts',
        unique_key = 'agent_id',
        strategy = 'check',
        check_cols = ['queue', 'team', 'contracted_hours_week'],
    )
}}

select
    agent_id,
    agent_name,
    team,
    queue,
    hire_date,
    contracted_hours_week
from {{ source('raw', 'agent_roster') }}

{% endsnapshot %}
