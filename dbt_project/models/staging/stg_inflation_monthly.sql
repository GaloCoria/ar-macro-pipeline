with source as (
    select * from {{ source('raw', 'inflation_monthly') }}
),

cleaned as (
    select
        date_trunc('month', cast(fecha as date))::date as month_start,
        cast(valor as double) as inflation_mom_pct,
        cast(ingested_at as timestamp) as ingested_at,
        row_number() over (
            partition by date_trunc('month', cast(fecha as date))::date
            order by cast(fecha as date) desc, cast(ingested_at as timestamp) desc
        ) as rn
    from source
    where fecha is not null
      and valor is not null
)

select
    month_start,
    inflation_mom_pct,
    ingested_at
from cleaned
where rn = 1
