"""
Fuente 1 - API REST de XM (operador del mercado electrico colombiano).
  - Metodo POST con un cuerpo JSON
  - Maximo 30 dias por consulta  ->  pedimos por VENTANAS
  - No requiere usuario ni clave
Documentacion: https://github.com/EquipoAnaliticaXM/API_XM
"""
# ---------------------------------------------------------------------------
# IMPORTS (traer codigo que ya existe)
# ---------------------------------------------------------------------------
from concurrent.futures import ThreadPoolExecutor
import pandas as pd     # pandas: libreria de tablas. "as pd" le pone el nombre corto pd.
                        # Aqui se usa para convertir la lista de filas en tabla (DataFrame).

from src import config  # config.py de este proyecto: URL de XM, fechas y lista de metricas.
from src.utils import guardar_bronce, http_json, log, ventanas, ya_existe
# Funciones de utils.py de este proyecto:
#   guardar_bronce: guarda la tabla en Parquet con 3 columnas de linaje
#   http_json:      le envia un pedido a una API y devuelve la respuesta; reintenta si falla
#   log:            escribe un mensaje en pantalla con la hora
#   ventanas:       parte un rango de fechas en bloques de 30 dias
#   ya_existe:      dice si el archivo ya esta en bronce (para no descargarlo otra vez)


# ---------------------------------------------------------------------------
# NOTA sobre "respuesta: dict" o "-> list" en las funciones:
# son ANOTACIONES DE TIPO. Dicen que tipo de dato se espera (dict = diccionario,
# str = texto, bool = verdadero/falso, list = lista) y que devuelve la funcion
# (-> list). Python no las obliga: sirven para que el codigo se entienda mejor.
# ---------------------------------------------------------------------------


def aplanar(respuesta: dict, periodo: str) -> list:
    """Convierte el JSON anidado de XM en filas planas, SIN cambiar los valores."""
    filas = []                                     # lista vacia donde se van guardando las filas
    # .get("Items", []) toma la lista "Items" de la respuesta;
    # si XM no la mando, devuelve una lista vacia [] en vez de fallar.
    for item in respuesta.get("Items", []):        # cada item es un dia (o corte del catalogo)
        if periodo == "hourly":                    # datos por hora (precio, demanda, generacion)
            for entidad in item.get("HourlyEntities", []):
                # Cada fila es un diccionario {columna: valor}.
                # ** desempaca el diccionario Values: agrega Hour01 ... Hour24 a la fila.
                filas.append({"Date": item.get("Date"), "Id": entidad.get("Id"), **entidad.get("Values", {})})
        elif periodo == "lists":                   # catalogos (ListadoRecursos en endpoint lists)
            for entidad in item.get("ListEntities", []):
                # En lists, cada elemento de ListEntities trae Id y un diccionario Values con sus atributos.
                filas.append({"Date": item.get("Date"), "Id": entidad.get("Id"), **entidad.get("Values", {})})
        else:                                      # datos diarios (embalses, aportes)
            for entidad in item.get("DailyEntities", []):
                filas.append({"Date": item.get("Date"), "Id": entidad.get("Id"), "Value": entidad.get("Value")})
    return filas                                   # entrega la lista de filas


def extraer_metrica(
    metrica: str,
    entidad: str,
    periodo: str,
    nombre: str,
    forzar: bool = False,
    desde=None,
) -> None:
    """Descarga una metrica de XM (en ventanas de 30 dias o consulta unica para lists) y la guarda en bronce."""
    # Compatibilidad si se llama con el orden (metrica, entidad, periodo, nombre, desde, forzar) de la Clase 06
    if not isinstance(forzar, bool) and isinstance(desde, bool):
        desde, forzar = forzar, desde
    fecha_desde = desde if desde is not None else config.FECHA_INICIO

    if ya_existe(nombre, forzar):                  # si el archivo ya esta en bronce...
        return                                     # ...termina aqui, sin descargar
    url = config.XM_URL.format(periodo=periodo)    # reemplaza {periodo} por hourly, daily o lists
    filas = []                                     # aqui se juntan las filas de todas las ventanas
    if periodo == "lists":
        # El endpoint lists no recibe fechas (StartDate/EndDate) y responde con ListEntities
        cuerpo = {"MetricId": metrica, "Entity": entidad}
        respuesta = http_json("POST", url, json=cuerpo)
        filas = aplanar(respuesta, periodo)
        log(f"   {metrica} (catalogo lists): {len(filas)} filas")
    else:
        bloques = list(ventanas(fecha_desde, config.FECHA_FIN, config.XM_MAX_DIAS))

        def descargar_ventana(rango):
            inicio, fin = rango
            cuerpo = {"MetricId": metrica, "Entity": entidad,
                      "StartDate": str(inicio), "EndDate": str(fin), "Filter": []}
            respuesta = http_json("POST", url, json=cuerpo)          # envia el pedido con POST
            nuevas = aplanar(respuesta, periodo)                     # JSON anidado -> filas
            log(f"   {metrica} {inicio} a {fin}: {len(nuevas)} filas")
            return nuevas

        workers = 8 if periodo == "daily" else 4
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for nuevas in pool.map(descargar_ventana, bloques):
                filas.extend(nuevas)
    # pd.DataFrame(filas) convierte la lista de filas en una tabla de pandas,
    # y guardar_bronce() la guarda en data/bronze/<nombre>.parquet
    guardar_bronce(pd.DataFrame(filas), nombre, fuente="XM", origen=f"{url} MetricId={metrica}")


def extraer_lista(metrica: str, entidad: str, nombre: str, forzar: bool = False) -> None:
    """Una lista de XM (por ejemplo, ListadoRecursos): una sola consulta al endpoint lists."""
    extraer_metrica(metrica, entidad, "lists", nombre, forzar=forzar)


def extraer(forzar: bool = False) -> None:
    """Descarga todas las metricas y listas de XM definidas en config.XM_METRICAS."""
    log("XM - API REST del mercado electrico")
    for item in config.XM_METRICAS:
        if len(item) == 5:
            metrica, entidad, periodo, nombre, desde = item
            extraer_metrica(metrica, entidad, periodo, nombre, forzar=forzar, desde=desde)
        else:
            metrica, entidad, periodo, nombre = item
            extraer_metrica(metrica, entidad, periodo, nombre, forzar=forzar)


# ---------------------------------------------------------------------------
# Este bloque solo se ejecuta cuando se corre ESTE archivo directamente:
#     python -m src.extract.xm
# Cuando otro archivo lo importa (como pipeline.py), este bloque NO se ejecuta.
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import sys      # sys.argv: lista con lo que se escribio en el comando
    extraer(forzar="--forzar" in sys.argv)   # True si el comando trae --forzar
