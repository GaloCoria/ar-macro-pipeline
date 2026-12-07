with distinct_types as (
    select distinct fx_type
    from {{ ref('stg_fx_quotes') }}
)

select
    fx_type,
    case fx_type
        when 'oficial' then 'Dólar Oficial'
        when 'blue' then 'Dólar Blue'
        when 'bolsa' then 'Dólar MEP (Bolsa)'
        when 'contadoconliqui' then 'Dólar CCL'
        when 'mayorista' then 'Dólar Mayorista'
        when 'cripto' then 'Dólar Cripto'
        when 'tarjeta' then 'Dólar Tarjeta'
        when 'solidario' then 'Dólar Solidario'
        else upper(left(fx_type, 1)) || substr(fx_type, 2)
    end as display_name,
    case
        when fx_type in ('oficial', 'mayorista', 'tarjeta', 'solidario') then 'Regulated'
        when fx_type in ('bolsa', 'contadoconliqui') then 'Financial'
        when fx_type in ('blue', 'cripto') then 'Parallel / Informal'
        else 'Other'
    end as market_category
from distinct_types
order by fx_type
