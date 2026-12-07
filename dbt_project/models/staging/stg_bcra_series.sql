with source as (
    select * from {{ source('raw', 'bcra_series') }}
),

cleaned as (
    select
        cast(fecha as date) as date_day,
        cast(variable_id as integer) as variable_id,
        trim(lower(variable_name)) as variable_name,
        cast(valor as double) as value,
        cast(ingested_at as timestamp) as ingested_at,
        row_number() over (
            partition by cast(fecha as date), cast(variable_id as integer)
            order by cast(ingested_at as timestamp) desc
        ) as rn
    from source
    where fecha is not null
      and valor is not null
)

select
    date_day,
    variable_id,
    variable_name,
    value,
    ingested_at
from cleaned
where rn = 1
