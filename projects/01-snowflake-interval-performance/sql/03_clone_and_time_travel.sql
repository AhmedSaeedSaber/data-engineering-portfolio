-- The two Snowflake features worth showing a data team, done on real tables.

-- Zero-copy clone: a full copy of the marts that costs nothing until one side changes.
create or replace database CONTACT_CENTRE_BACKUP clone CONTACT_CENTRE;
select count(*) as rows_in_clone from CONTACT_CENTRE_BACKUP.MARTS.FCT_INTERVAL_PERFORMANCE;

-- Time travel: what the fact table looked like before the last incremental run.
select count(*) as rows_one_run_ago
from CONTACT_CENTRE.MARTS.FCT_INTERVAL_PERFORMANCE at (offset => -60 * 10);

drop database if exists CONTACT_CENTRE_BACKUP;
