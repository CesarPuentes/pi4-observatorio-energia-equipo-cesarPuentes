-- STAGING: el indice ONI de NOAA, UNA FILA POR MES (a partir de la tabla limpia de Plata).
select
    cast(fecha as date)         as mes,
    periodo,
    cast(oni as double)         as oni,
    fase_enso
from {{ ref('stg_noaa_oni') }}
