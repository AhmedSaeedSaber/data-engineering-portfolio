-- Run once in a Snowflake trial, as ACCOUNTADMIN, then hand the rest to TRANSFORMER.
-- Everything here fits inside the $400 trial credit: the warehouse is XS and suspends
-- after a minute idle, so a full rebuild costs a few cents.

create warehouse if not exists TRANSFORM_WH
  warehouse_size = 'XSMALL'
  auto_suspend = 60
  auto_resume = true
  initially_suspended = true
  comment = 'dbt transformations for the contact-centre project';

create database if not exists CONTACT_CENTRE;
create schema if not exists CONTACT_CENTRE.RAW;
create schema if not exists CONTACT_CENTRE.STAGING;
create schema if not exists CONTACT_CENTRE.MARTS;

create role if not exists TRANSFORMER;
grant usage on warehouse TRANSFORM_WH to role TRANSFORMER;
grant all privileges on database CONTACT_CENTRE to role TRANSFORMER;
grant role TRANSFORMER to user <your_user>;

create file format if not exists CONTACT_CENTRE.RAW.CSV_GZ
  type = csv
  field_delimiter = ','
  skip_header = 1
  empty_field_as_null = true
  compression = auto;

create stage if not exists CONTACT_CENTRE.RAW.EXTRACTS
  file_format = CONTACT_CENTRE.RAW.CSV_GZ;

create table if not exists CONTACT_CENTRE.RAW.AGENT_INTERVAL (
  interval_start_utc timestamp_ntz,
  agent_id varchar,
  queue varchar,
  team varchar,
  scheduled_seconds number,
  login_seconds number,
  available_seconds number,
  talk_seconds number,
  hold_seconds number,
  acw_seconds number,
  idle_seconds number,
  aux_seconds number,
  calls_handled number
)
cluster by (to_date(interval_start_utc));

create table if not exists CONTACT_CENTRE.RAW.STAFFING_PLAN (
  plan_date date,
  queue varchar,
  interval_start_utc timestamp_ntz,
  required_agents number,
  forecast_contacts number
)
cluster by (plan_date);

create table if not exists CONTACT_CENTRE.RAW.AGENT_ROSTER (
  agent_id varchar,
  agent_name varchar,
  team varchar,
  queue varchar,
  hire_date date,
  contracted_hours_week number
);

-- Upload the three .csv.gz files from data/raw with PUT, then load them.
-- PUT file://<absolute_path>/data/raw/agent_interval.csv.gz @CONTACT_CENTRE.RAW.EXTRACTS
--   auto_compress = false overwrite = true;
put file://data/raw/agent_interval.csv.gz @CONTACT_CENTRE.RAW.EXTRACTS auto_compress = false overwrite = true;
put file://data/raw/staffing_plan.csv.gz @CONTACT_CENTRE.RAW.EXTRACTS auto_compress = false overwrite = true;
put file://data/raw/agent_roster.csv.gz @CONTACT_CENTRE.RAW.EXTRACTS auto_compress = false overwrite = true;

copy into CONTACT_CENTRE.RAW.AGENT_INTERVAL
  from @CONTACT_CENTRE.RAW.EXTRACTS/agent_interval.csv.gz
  on_error = abort_statement;

copy into CONTACT_CENTRE.RAW.STAFFING_PLAN
  from @CONTACT_CENTRE.RAW.EXTRACTS/staffing_plan.csv.gz
  on_error = abort_statement;

copy into CONTACT_CENTRE.RAW.AGENT_ROSTER
  from @CONTACT_CENTRE.RAW.EXTRACTS/agent_roster.csv.gz
  on_error = abort_statement;

select 'agent_interval' as table_name, count(*) as rows from CONTACT_CENTRE.RAW.AGENT_INTERVAL
union all
select 'staffing_plan', count(*) from CONTACT_CENTRE.RAW.STAFFING_PLAN
union all
select 'agent_roster', count(*) from CONTACT_CENTRE.RAW.AGENT_ROSTER;
