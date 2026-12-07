-- Ensure BCRA international reserves are strictly positive whenever reported.
select
    date_day,
    reservas_internacionales_musd
from {{ ref('fct_macro_daily') }}
where reservas_internacionales_musd is not null
  and reservas_internacionales_musd <= 0
