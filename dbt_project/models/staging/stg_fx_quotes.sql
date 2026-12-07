dañlwith source as (
    select * from {{ source('raw', 'fx_quotes') }}
),

cleaned as (
    select
        cast(fecha as date) as date_day,
        trim(lower(casa)) as fx_type,
        cast(compra as double) as buy_rate,
        cast(venta as double) as sell_rate,
        cast(ingested_at as timestamp) as ingested_at,
        row_number() over (
            partition by cast(fecha as date), trim(lower(casa))
            order by cast(ingested_at as timestamp) desc
        ) as rn
    from source
    where fecha is not null
      and casa is not null
      and venta is not null
      and cast(venta as double) > 0
)

select
    date_day,
    fx_type,
    buy_rate,
    sell_rate,
    case
        when buy_rate is not null and buy_rate > 0 then round((buy_rate + sell_rate) / 2.0, 4)
        else sell_rate
    end as mid_rate,
    case
        when buy_rate is not null and buy_rate > 0
            then round(((sell_rate - buy_rate) / buy_rate) * 100.0, 4)
        else null
    end as spread_pct,
    ingested_at
from cleaned
where rn = 1
