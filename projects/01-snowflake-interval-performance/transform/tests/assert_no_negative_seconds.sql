-- A row with a negative duration is a load error, not a business pattern.
select *
from {{ ref('fct_interval_performance') }}
where scheduled_seconds < 0
   or login_seconds < 0
   or talk_seconds < 0
   or hold_seconds < 0
   or acw_seconds < 0
   or idle_seconds < 0
   or aux_seconds < 0
