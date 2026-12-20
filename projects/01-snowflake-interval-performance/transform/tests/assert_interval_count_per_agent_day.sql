-- A scheduled agent works eight hours, so 32 intervals, never more.
select local_date, agent_id, count(*) as intervals
from {{ ref('fct_interval_performance') }}
group by 1, 2
having count(*) > 32
