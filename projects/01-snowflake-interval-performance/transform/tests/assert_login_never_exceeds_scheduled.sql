select *
from {{ ref('fct_interval_performance') }}
where login_seconds > scheduled_seconds
