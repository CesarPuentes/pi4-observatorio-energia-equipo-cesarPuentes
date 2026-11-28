-- Tabla de HECHOS (Pregunta Propia P6): Cruce mensual de Clima Local en Antioquia (IDEAM),
-- Municipios Oficiales (DANE DIVIPOLA), Ventas y Exposicion a Bolsa de EnerAndes, Precios XM y Fase ENSO (NOAA).
-- Grano: un mes calendario (mes_id / mes) y un municipio de Antioquia con ventas (municipio_id / cod_mpio).

with ventas_mpio as (
    select
        v.mes_id,
        v.fecha                                                                         as mes,
        v.municipio_id,
        v.cod_mpio,
        sum(v.energia_kwh)                                                              as energia_total_kwh,
        sum(case when v.tipo_compra = 'Bolsa' then v.energia_kwh else 0.0 end)          as energia_bolsa_kwh,
        sum(case when v.tipo_compra = 'Contrato' then v.energia_kwh else 0.0 end)       as energia_contrato_kwh,
        sum(coalesce(v.valor_cop, 0.0))                                                 as valor_facturado_cop,
        sum(v.clientes)                                                                 as clientes_totales
    from {{ ref('fact_ventas_mensual') }} as v
    group by 1, 2, 3, 4
),
clima_mpio as (
    select
        cast(date_trunc('month', c.fecha) as date)                                      as mes,
        c.municipio_id,
        sum(coalesce(c.precipitacion_mm, 0.0))                                          as lluvia_mensual_mm,
        avg(c.precipitacion_mm)                                                         as lluvia_media_diaria_mm,
        avg(c.temp_media_c)                                                             as temp_media_c,
        max(c.temp_max_c)                                                               as temp_max_c,
        count(case when coalesce(c.precipitacion_mm, 0.0) > 1.0 then 1 end)             as dias_con_lluvia
    from {{ ref('fact_clima_diario') }} as c
    group by 1, 2
)

select
    cast(v.mes_id as varchar) || '|' || v.municipio_id                                  as clima_ventas_id,
    v.mes_id,
    v.mes,
    v.municipio_id,
    v.cod_mpio,
    m.municipio,
    m.latitud,
    m.longitud,
    round(v.energia_total_kwh / 1e6, 3)                                                 as energia_total_gwh,
    round(v.energia_bolsa_kwh / 1e6, 3)                                                 as energia_bolsa_gwh,
    round(v.energia_contrato_kwh / 1e6, 3)                                              as energia_contrato_gwh,
    round(100.0 * v.energia_bolsa_kwh / nullif(v.energia_total_kwh, 0.0), 1)            as pct_exposicion_bolsa,
    round(v.valor_facturado_cop / 1e6, 2)                                               as facturacion_millones_cop,
    v.clientes_totales,
    round(cm.lluvia_mensual_mm, 1)                                                      as lluvia_mensual_mm,
    round(cm.lluvia_media_diaria_mm, 2)                                                 as lluvia_media_diaria_mm,
    round(cm.temp_media_c, 2)                                                           as temp_media_c,
    round(cm.temp_max_c, 2)                                                             as temp_max_c,
    coalesce(cm.dias_con_lluvia, 0)                                                     as dias_con_lluvia,
    mm.precio_bolsa_cop_kwh,
    mm.precio_contrato_cop_kwh,
    round(
        case
            when mm.precio_bolsa_cop_kwh is not null and mm.precio_contrato_cop_kwh is not null
            then v.energia_bolsa_kwh * (mm.precio_bolsa_cop_kwh - mm.precio_contrato_cop_kwh) / 1e6
            else 0.0
        end,
        2
    )                                                                                   as sobrecosto_bolsa_millones_cop,
    coalesce(mm.oni, 0.0)                                                               as oni,
    coalesce(mm.fase_enso, 'Neutral')                                                   as fase_enso
from ventas_mpio as v
inner join {{ ref('dim_municipio') }} as m
    on v.municipio_id = m.municipio_id
left join clima_mpio as cm
    on v.mes = cm.mes
   and v.municipio_id = cm.municipio_id
left join {{ ref('fact_mercado_mensual') }} as mm
    on v.mes_id = mm.mes_id
order by v.mes_id, energia_total_gwh desc
