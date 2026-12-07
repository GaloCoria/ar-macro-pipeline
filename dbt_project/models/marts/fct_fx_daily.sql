with fx as (
    select * from {{ ref('stg_fx_quotes') }}
),

oficial as (
    select
        date_day,
        sell_rate as oficial_sell_rate
    from fx
    where fx_type = 'oficial'
),

enriched as (
    select
        fx.date_day,
        fx.fx_type,
        fx.buy_rate,
        fx.sell_rate,
        fx.mid_rate,
        fx.spread_pct,
        o.oficial_sell_rate,
        case
            when o.oficial_sell_rate is not null and o.oficial_sell_rate > 0
                then round(((fx.sell_rate / o.oficial_sell_rate) - 1.0) * 100.0, 2)
            else null
        end as fx_gap_pct,
        lag(fx.sell_rate) over (
            partition by fx.fx_type
            order by fx.date_day
        ) as prev_sell_rate,
        round(
            avg(fx.sell_rate) over (
                partition by fx.fx_type
                order by fx.date_day
                rows between 29 preceding and current row
            ),
            4
        ) as rolling_30d_avg_sell
    from fx
    left join oficial o
        on fx.date_day = o.date_day
)

select
    md5(cast(date_day as varchar) || '|' || fx_type) as fx_daily_key,
    date_day,
    fx_type,
    buy_rate,
    sell_rate,
    mid_rate,
    spread_pct,
    oficial_sell_rate,
    fx_gap_pct,
    case
        when prev_sell_rate is not null and prev_sell_rate > 0
            then round(((sell_rate / prev_sell_rate) - 1.0) * 100.0, 4)
        else null
    end as daily_change_pct,
    rolling_30d_avg_sell
from enriched
order by date_day, fx_type
