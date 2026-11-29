-- STAGING: precio de bolsa y demanda, UNA FILA POR HORA (a partir de las tablas limpias de Plata).
select
    cast(p.fecha as date)                   as fecha,
    cast(p.hora as integer) - 1             as hora_0_23,
    cast(p.hora as integer)                 as hora,
    cast(p.precio_bolsa_cop_kwh as double)  as precio_cop_kwh,
    cast(d.demanda_real_kwh as double)      as demanda_kwh
from {{ ref('stg_xm_precio_bolsa') }} as p
join {{ ref('stg_xm_demanda') }} as d
    on cast(p.fecha as date) = cast(d.fecha as date)
   and cast(p.hora as integer) = cast(d.hora as integer)
