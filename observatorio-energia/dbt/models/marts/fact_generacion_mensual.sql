-- Tabla de HECHOS: generacion por TIPO de planta, UN MES Y UN TIPO por fila (2024 a 2026).
-- Grano: un mes calendario (mes) y una tecnologia de generacion (tipo).
-- Responde: P3 (matriz de generacion hidraulica, termica, solar, eolica y cogeneracion, y como cambia en epoca seca).

with por_mes as (
    select
        cast(date_trunc('month', fecha) as date)            as mes,
        tipo,
        sum(energia_kwh) / 1e6                              as energia_gwh
    from {{ ref('stg_generacion_diaria') }}
    group by all
)

select
    strftime(p.mes, '%Y-%m') || '|' || p.tipo               as generacion_mensual_id,
    cast(strftime(p.mes, '%Y%m') as integer)                as mes_id,
    p.mes                                                   as mes,
    p.tipo                                                  as tipo,
    round(p.energia_gwh, 1)                                 as energia_gwh,
    round(p.energia_gwh / sum(p.energia_gwh) over (partition by p.mes) * 100.0, 1) as participacion_pct,
    round(coalesce(o.oni, 0.0), 2)                          as oni,
    coalesce(o.fase_enso, 'Neutral')                        as fase_enso
from por_mes as p
left join {{ ref('stg_oni') }} as o
    on p.mes = o.mes
order by p.mes, energia_gwh desc
