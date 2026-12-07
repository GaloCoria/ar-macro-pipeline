with date_bounds as (
    select
        least(
            (select min(date_day) from {{ ref('stg_fx_quotes') }}),
            (select min(date_day) from {{ ref('stg_bcra_series') }})
        ) as min_date,
        greatest(
            (select max(date_day) from {{ ref('stg_fx_quotes') }}),
            (select max(date_day) from {{ ref('stg_bcra_series') }})
        ) as max_date
),

spine as (
    select
        cast(gs as date) as date_day
    from date_bounds,
    generate_series(min_date, max_date, interval 1 day) as t(gs)
)

select
    date_day,
    extract(year from date_day)::integer as year,
    extract(quarter from date_day)::integer as quarter,
    extract(month from date_day)::integer as month,
    date_trunc('month', date_day)::date as month_start,
    extract(day from date_day)::integer as day_of_month,
    extract(isodow from date_day)::integer as day_of_week,
    extract(isodow from date_day) in (6, 7) as is_weekend
from spine
order by date_day
