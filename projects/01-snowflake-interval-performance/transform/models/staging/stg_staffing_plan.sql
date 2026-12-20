with source as (

    select * from {{ source('raw', 'staffing_plan') }}

),

renamed as (

    select
        plan_date,
        queue,
        interval_start_utc,
        date_part('hour', convert_timezone('UTC', 'Africa/Cairo', interval_start_utc)) as local_hour,
        required_agents,
        forecast_contacts,
        round(forecast_contacts / nullif(required_agents, 0), 1) as contacts_per_required_agent
    from source

)

select * from renamed
