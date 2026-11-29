-- STAGING: precio de bolsa diario ponderado y precio de contrato, UNA FILA POR DIA (desde 2023).
select
    cast(b.fecha as date)                       as fecha,
    cast(b.precio_bolsa_cop_kwh as double)      as precio_bolsa_cop_kwh,
    cast(c.precio_contrato_cop_kwh as double)   as precio_contrato_cop_kwh
from {{ ref('stg_xm_precio_bolsa_diario') }} as b
left join {{ ref('stg_xm_precio_contrato') }} as c
    on cast(b.fecha as date) = cast(c.fecha as date)
