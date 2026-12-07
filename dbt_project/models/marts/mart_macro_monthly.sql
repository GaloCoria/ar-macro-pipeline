with macro_monthly_agg as (
    select
        month_start,
        round(avg(reservas_internacionales_musd), 2) as avg_reservas_musd,
        round(avg(base_monetaria_mars), 2) as avg_base_monetaria_mars,
        round(avg(tasa_badlar_tna), 2) as avg_badlar_tna,
        round(avg(usd_oficial), 2) as avg_usd_oficial,
        round(avg(usd_blue), 2) as avg_usd_blue,
        round(avg(usd_mep), 2) as avg_usd_mep,
        round(avg(usd_ccl), 2) as avg_usd_ccl,
        round(avg(brecha_blue_pct), 2) as avg_brecha_blue_pct,
        round(avg(brecha_mep_pct), 2) as avg_brecha_mep_pct,
        round(avg(country_risk_bps), 2) as avg_country_risk_bps
    from {{ ref('fct_macro_daily') }}
    group by month_start
),

ipc as (
    select
        month_start,
        ipc_index,
        lag(ipc_index, 1) over (order by month_start) as prev_month_ipc,
        lag(ipc_index, 12) over (order by month_start) as prev_year_ipc
    from {{ ref('stg_indec_ipc') }}
),

infl as (
    select
        month_start,
        inflation_mom_pct
    from {{ ref('stg_inflation_monthly') }}
),

combined as (
    select
        m.month_start,
        extract(year from m.month_start)::integer as year,
        extract(month from m.month_start)::integer as month,
        ipc.ipc_index,
        coalesce(
            infl.inflation_mom_pct,
            case
                when ipc.prev_month_ipc is not null and ipc.prev_month_ipc > 0
                    then round(((ipc.ipc_index / ipc.prev_month_ipc) - 1.0) * 100.0, 2)
                else null
            end
        ) as inflation_mom_pct,
        case
            when ipc.prev_year_ipc is not null and ipc.prev_year_ipc > 0
                then round(((ipc.ipc_index / ipc.prev_year_ipc) - 1.0) * 100.0, 2)
            else null
        end as inflation_yoy_pct,
        m.avg_reservas_musd,
        m.avg_base_monetaria_mars,
        m.avg_badlar_tna,
        m.avg_usd_oficial,
        m.avg_usd_blue,
        m.avg_usd_mep,
        m.avg_usd_ccl,
        m.avg_brecha_blue_pct,
        m.avg_brecha_mep_pct,
        m.avg_country_risk_bps,
        lag(m.avg_usd_oficial) over (order by m.month_start) as prev_avg_usd_oficial
    from macro_monthly_agg m
    left join ipc on m.month_start = ipc.month_start
    left join infl on m.month_start = infl.month_start
)

select
    month_start,
    year,
    month,
    ipc_index,
    inflation_mom_pct,
    inflation_yoy_pct,
    avg_reservas_musd,
    avg_base_monetaria_mars,
    avg_badlar_tna,
    round(avg_badlar_tna / 12.0, 2) as avg_badlar_monthly_approx_pct,
    case
        when avg_badlar_tna is not null and inflation_mom_pct is not null
            then round(((1.0 + (avg_badlar_tna / 1200.0)) / (1.0 + (inflation_mom_pct / 100.0)) - 1.0) * 100.0, 2)
        else null
    end as real_monthly_rate_pct,
    avg_usd_oficial,
    case
        when prev_avg_usd_oficial is not null and prev_avg_usd_oficial > 0 and avg_usd_oficial is not null
            then round(((avg_usd_oficial / prev_avg_usd_oficial) - 1.0) * 100.0, 2)
        else null
    end as devaluation_oficial_mom_pct,
    avg_usd_blue,
    avg_usd_mep,
    avg_usd_ccl,
    avg_brecha_blue_pct,
    avg_brecha_mep_pct,
    avg_country_risk_bps
from combined
order by month_start
