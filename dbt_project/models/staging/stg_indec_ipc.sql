with source as (
    select * from {{ source('raw', 'indec_ipc') }}
),

cleaned as (
    select
        date_trunc('month', cast(fecha as date))::date as month_start,
        series_id,
        cast(ipc_index as double) as ipc_index,
        cast(ingested_at as timestamp) as ingested_at,
        row_number() over (
            partition by date_trunc('month', cast(fecha as date))::date
            order by cast(ingested_at as timestamp) desc
        ) as rn
    from source
    where fecha is not null
      and ipc_index is not null
)

select
    month_start,
    series_id,
    ipc_index,
    ingested_at
from cleaned
where rn = 1
