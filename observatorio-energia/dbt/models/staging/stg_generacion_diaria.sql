-- STAGING: generacion por TIPO de planta, UNA FILA POR DIA Y TIPO.
select
    cast(g.fecha as date)                               as fecha,
    coalesce(r.tipo_generacion, 'OTRO')                 as tipo,
    sum(cast(g.generacion_kwh as double))               as energia_kwh
from {{ ref('stg_xm_generacion_recurso') }} as g
left join {{ ref('stg_xm_listado_recursos') }} as r
    on g.codigo_recurso = r.codigo_recurso
where coalesce(r.tipo_generacion, 'OTRO') <> 'NO ESPECIFICADO'
group by all
