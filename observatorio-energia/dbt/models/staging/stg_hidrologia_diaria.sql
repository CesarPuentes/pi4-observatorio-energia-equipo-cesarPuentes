-- STAGING: embalses y aportes hidricos, UNA FILA POR DIA (desde 2015).
select
    cast(e.fecha as date)                                                   as fecha,
    cast(e.volumen_util_pct as double)                                      as embalses_pct,
    cast(a.aportes_energia_kwh as double)                                   as aportes_energia_kwh,
    cast(m.aportes_media_kwh as double)                                     as aportes_media_kwh,
    cast(a.aportes_energia_kwh as double)
        / nullif(cast(m.aportes_media_kwh as double), 0) * 100.0            as aportes_pct
from {{ ref('stg_xm_embalses') }} as e
left join {{ ref('stg_xm_aportes') }} as a
    on cast(e.fecha as date) = cast(a.fecha as date)
left join {{ ref('stg_xm_aportes_media') }} as m
    on cast(e.fecha as date) = cast(m.fecha as date)
