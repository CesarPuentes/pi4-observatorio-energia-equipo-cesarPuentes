"""
Escribe un resumen de la capa oro en la pagina de la ejecucion de GitHub Actions.

GitHub le da a cada paso la variable de entorno GITHUB_STEP_SUMMARY: la ruta
de un archivo. Lo que se escriba ahi en Markdown aparece como una tabla en la
pagina de la ejecucion, sin abrir los registros de cada paso.
En el computador esa variable no existe: el resumen se muestra en la terminal.

Uso:
    python -m src.resumen_actions
"""
# ---------------------------------------------------------------------------
# IMPORTS
# ---------------------------------------------------------------------------
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from src import config


def generar_resumen_markdown(carpeta: Path | None = None) -> str:
    """Construye la tabla Markdown con el conteo de filas de cada archivo Parquet en data/gold/."""
    carpeta_oro = carpeta if carpeta is not None else (config.RAIZ / "data" / "gold")
    colombia = timezone(timedelta(hours=-5))
    ahora = datetime.now(colombia).strftime("%Y-%m-%d %H:%M")
    lineas = [
        f"### Capa oro actualizada el {ahora} (hora Colombia)",
        "",
        "| Tabla | Filas |",
        "|---|---:|",
    ]
    for archivo in sorted(carpeta_oro.glob("*.parquet")):
        filas = len(pd.read_parquet(archivo))
        lineas.append(f"| {archivo.stem} | {filas:,} |")
    return "\n".join(lineas) + "\n"


def main(carpeta: Path | None = None) -> str:
    texto = generar_resumen_markdown(carpeta)
    destino = os.environ.get("GITHUB_STEP_SUMMARY")
    if destino:
        with open(destino, "a", encoding="utf-8") as f:
            f.write(texto)
    else:
        print(texto)
    return texto


if __name__ == "__main__":
    main()
