-- Vista STAGING: media historica diaria de aportes hidricos de XM (ya limpia en plata).
select *
from {{ source('plata', 'xm_aportes_media') }}
