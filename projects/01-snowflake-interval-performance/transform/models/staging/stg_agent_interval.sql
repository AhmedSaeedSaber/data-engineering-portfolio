with source as (

    select * from {{ source('raw', 'agent_interval') }}

),

renamed as (

    select
        interval_start_utc,
        {{ add_minutes('interval_start_utc', 15) }}                  as interval_end_utc,
        {{ to_local('interval_start_utc') }}                          as interval_start_local,
        {{ as_date(to_local('interval_start_utc')) }}                 as local_date,
        {{ hour_of(to_local('interval_start_utc')) }}                 as local_hour,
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
        round((talk_seconds + hold_seconds + acw_seconds) / nullif(login_seconds, 0) * 100, 2) as occupancy_pct,
        round(login_seconds / nullif(scheduled_seconds, 0) * 100, 2)  as adherence_pct,
        login_seconds - available_seconds                             as unavailable_seconds
    from source

)

select * from renamed
