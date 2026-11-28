-- Tabla de HECHOS: el mercado electrico y el clima macro (ENSO), UN MES por fila (desde 2015).
-- Grano: un mes calendario (mes_id = AAAAMM / mes = AAAA-MM-01).
-- Responde: P1 (embalses 2015-2026), P2 (ONI, aportes y precio de bolsa) y sirve para P5 (precio de bolsa vs contrato).

with hidrologia as (
    select
        cast(date_trunc('month', fecha) as date)            as mes,
        avg(embalses_pct)                                   as embalses_pct,
        avg(aportes_pct)                                    as aportes_pct,
        avg(aportes_energia_kwh) / 1000000.0                as aportes_gwh_dia
    from {{ ref('stg_hidrologia_diaria') }}
    group by 1
),
precio as (
    select
        cast(date_trunc('month', fecha) as date)            as mes,
        avg(precio_bolsa_cop_kwh)                           as precio_bolsa_cop_kwh,
        avg(precio_contrato_cop_kwh)                        as precio_contrato_cop_kwh
    from {{ ref('stg_precios_diarios') }}
    group by 1
)

select
    cast(strftime(h.mes, '%Y%m') as integer)                as mes_id,
    cast(h.mes as date)                                     as mes,
    strftime(h.mes, '%Y-%m')                                as periodo,
    round(h.embalses_pct, 1)                                as embalses_pct,
    round(h.aportes_pct, 1)                                 as aportes_pct,
    round(h.aportes_gwh_dia, 2)                             as aportes_gwh_dia,
    round(p.precio_bolsa_cop_kwh, 1)                        as precio_bolsa_cop_kwh,
    round(p.precio_contrato_cop_kwh, 1)                     as precio_contrato_cop_kwh,
    round(coalesce(o.oni, 0.0), 2)                          as oni,
    coalesce(o.fase_enso, 'Neutral')                        as fase_enso
from hidrologia as h
left join precio as p
    on h.mes = p.mes
left join {{ ref('stg_oni') }} as o
    on h.mes = o.mes
order by mes_id
