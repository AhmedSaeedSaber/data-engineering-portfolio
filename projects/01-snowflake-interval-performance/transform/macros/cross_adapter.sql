{#- The models are written once and run on DuckDB locally and Snowflake when there is an account.
    Only three things actually differ, so they are the only things that get a macro. -#}

{% macro to_local(column, tz='Africa/Cairo') %}
    {{ return(adapter.dispatch('to_local', 'contact_centre')(column, tz)) }}
{% endmacro %}

{% macro default__to_local(column, tz) %}
    convert_timezone('UTC', '{{ tz }}', {{ column }})
{% endmacro %}

{% macro duckdb__to_local(column, tz) %}
    (({{ column }} at time zone 'UTC') at time zone '{{ tz }}')
{% endmacro %}

{% macro add_minutes(column, minutes) %}
    {{ return(adapter.dispatch('add_minutes', 'contact_centre')(column, minutes)) }}
{% endmacro %}

{% macro default__add_minutes(column, minutes) %}
    dateadd('minute', {{ minutes }}, {{ column }})
{% endmacro %}

{% macro duckdb__add_minutes(column, minutes) %}
    ({{ column }} + to_minutes({{ minutes }}))
{% endmacro %}

{% macro hour_of(column) %}
    {{ return(adapter.dispatch('hour_of', 'contact_centre')(column)) }}
{% endmacro %}

{% macro default__hour_of(column) %}
    date_part('hour', {{ column }})
{% endmacro %}

{% macro duckdb__hour_of(column) %}
    extract(hour from {{ column }})
{% endmacro %}

{% macro as_date(column) %}
    {{ return(adapter.dispatch('as_date', 'contact_centre')(column)) }}
{% endmacro %}

{% macro default__as_date(column) %}
    to_date({{ column }})
{% endmacro %}

{% macro duckdb__as_date(column) %}
    cast({{ column }} as date)
{% endmacro %}

{#- Use the custom schema name as written, so marts live in `marts` on every target
    instead of being prefixed with the profile's default schema. -#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}

{% macro days_before(column, days) %}
    {{ return(adapter.dispatch('days_before', 'contact_centre')(column, days)) }}
{% endmacro %}

{% macro default__days_before(column, days) %}
    dateadd('day', -{{ days }}, {{ column }})
{% endmacro %}

{% macro duckdb__days_before(column, days) %}
    ({{ column }} - to_days({{ days }}))
{% endmacro %}
