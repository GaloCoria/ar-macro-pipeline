with dates as (
    select date_day, month_start, is_weekend
    from {{ ref('dim_date') }}
),

bcra_pivoted as (
    select
        date_day,
        max(case when variable_name = 'reservas_internacionales_musd' then value end) as reservas_internacionales_musd,
        max(case when variable_name = 'tipo_cambio_mayorista_a3500' then value end) as tc_mayorista_a3500,
        max(case when variable_name = 'tasa_badlar_privados_tna' then value end) as tasa_badlar_tna,
        max(case when variable_name = 'base_monetaria_mars' then value end) as base_monetaria_mars
    from {{ ref('stg_bcra_series') }}
    group by date_day
),

fx_pivoted as (
    select
        date_day,
        max(case when fx_type = 'oficial' then sell_rate end) as usd_oficial,
        max(case when fx_type = 'blue' then sell_rate end) as usd_blue,
        max(case when fx_type = 'bolsa' then sell_rate end) as usd_mep,
        max(case when fx_type = 'contadoconliqui' then sell_rate end) as usd_ccl
    from {{ ref('stg_fx_quotes') }}
    group by date_day
),

risk as (
    select date_day, country_risk_bps
    from {{ ref('stg_country_risk') }}
),

joined as (
    select
        d.date_day,
        d.month_start,
        d.is_weekend,
        b.reservas_internacionales_musd,
        b.tc_mayorista_a3500,
        b.tasa_badlar_tna,
        b.base_monetaria_mars,
        f.usd_oficial,
        f.usd_blue,
        f.usd_mep,
        f.usd_ccl,
        r.country_risk_bps
    from dates d
    left join bcra_pivoted b on d.date_day = b.date_day
    left join fx_pivoted f on d.date_day = f.date_day
    left join risk r on d.date_day = r.date_day
    where b.date_day is not null
       or f.date_day is not null
       or r.date_day is not null
)

select
    date_day,
    month_start,
    is_weekend,
    reservas_internacionales_musd,
    tc_mayorista_a3500,
    tasa_badlar_tna,
    base_monetaria_mars,
    usd_oficial,
    usd_blue,
    usd_mep,
    usd_ccl,
    country_risk_bps,
    case
        when usd_oficial is not null and usd_oficial > 0 and usd_blue is not null
            then round(((usd_blue / usd_oficial) - 1.0) * 100.0, 2)
        else null
    end as brecha_blue_pct,
    case
        when usd_oficial is not null and usd_oficial > 0 and usd_mep is not null
            then round(((usd_mep / usd_oficial) - 1.0) * 100.0, 2)
        else null
    end as brecha_mep_pct,
    case
        when usd_oficial is not null and usd_oficial > 0 and usd_ccl is not null
            then round(((usd_ccl / usd_oficial) - 1.0) * 100.0, 2)
        else null
    end as brecha_ccl_pct
from joined
order by date_day
