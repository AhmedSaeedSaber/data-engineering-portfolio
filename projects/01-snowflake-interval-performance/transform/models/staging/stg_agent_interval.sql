with source as (

    select * from {{ source('raw', 'agent_interval') }}

),

renamed as (

    select
        interval_start_utc,
        dateadd('minute', 15, interval_start_utc)          as interval_end_utc,
        convert_timezone('UTC', 'Africa/Cairo', interval_start_utc) as interval_start_local,
        to_date(convert_timezone('UTC', 'Africa/Cairo', interval_start_utc)) as local_date,
        date_part('hour', convert_timezone('UTC', 'Africa/Cairo', interval_start_utc)) as local_hour,
        agent_id,
        queue,
        team,
        scheduled_seconds,
        login_seconds,
        available_seconds,
        talk_seconds,
        hold_seconds,
        acw_seconds,
        idle_seconds,
        aux_seconds,
        calls_handled,
        round(talk_seconds / nullif(login_seconds, 0) * 100, 2)    as occupancy_pct,
        round(login_seconds / nullif(scheduled_seconds, 0) * 100, 2) as adherence_pct,
        login_seconds - available_seconds                          as unavailable_seconds
    from source

)

select * from renamed
