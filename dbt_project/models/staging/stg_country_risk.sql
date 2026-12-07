with source as (
    select * from {{ source('raw', 'country_risk') }}
),

cleaned as (
    select
        cast(fecha as date) as date_day,
        cast(valor as double) as country_risk_bps,
        cast(ingested_at as timestamp) as ingested_at,
        row_number() over (
            partition by cast(fecha as date)
            order by cast(ingested_at as timestamp) desc
        ) as rn
    from source
    where fecha is not null
      and valor is not null
      and cast(valor as double) > 0
)

select
    date_day,
    country_risk_bps,
    ingested_at
from cleaned
where rn = 1
