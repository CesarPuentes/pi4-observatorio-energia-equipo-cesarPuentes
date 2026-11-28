-- Vista STAGING: precio promedio diario de contratos de XM (ya limpio en plata, 2023-2026).
select *
from {{ source('plata', 'xm_precio_contrato') }}
