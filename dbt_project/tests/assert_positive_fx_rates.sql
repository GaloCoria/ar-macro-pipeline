-- Ensure no FX sell rate is zero or negative in the Gold fact table.
select
    date_day,
    fx_type,
    sell_rate
from {{ ref('fct_fx_daily') }}
where sell_rate <= 0
