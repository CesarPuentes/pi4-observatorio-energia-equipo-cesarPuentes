-- Vista STAGING: precio de bolsa diario ponderado de XM (ya limpio en plata, 2023-2026).
select *
from {{ source('plata', 'xm_precio_bolsa_diario') }}
