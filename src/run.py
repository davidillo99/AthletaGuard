"""Arranque con un solo comando: prepara lo que falte y levanta la API y el dashboard.

Uso desde la raíz del repositorio:
    python -m src.run                 # ingesta y entrenamiento solo si faltan; después, el servidor
    python -m src.run --reconstruir   # repite la ingesta y el entrenamiento aunque ya existan
    python -m src.run --solo-preparar # prepara datos y modelo sin arrancar el servidor
    python -m src.run --puerto 9000   # cambia el puerto (también con la variable PORT)
"""

import argparse
import time

import uvicorn

from src.config import DB_PATH, HOST, MODEL_PATH, PORT
from src.logs import configurar_logs
from src.pipeline import ingest, train

logger = configurar_logs().getChild("run")


def leer_argumentos(argumentos=None):
    """Interpreta las opciones de la línea de comandos."""
    parser = argparse.ArgumentParser(description="Arranca AthletaGuard con un solo comando.")
    parser.add_argument("--reconstruir", action="store_true", help="repite la ingesta y el entrenamiento")
    parser.add_argument("--solo-preparar", action="store_true", help="no arranca el servidor")
    parser.add_argument("--host", default=HOST, help=f"interfaz de red (por defecto {HOST})")
    parser.add_argument("--puerto", type=int, default=PORT, help=f"puerto (por defecto {PORT})")
    return parser.parse_args(argumentos)


def ejecutar_paso(nombre, funcion):
    """Ejecuta un paso del pipeline y registra cuánto tarda."""
    logger.info("%s: inicio", nombre)
    inicio = time.perf_counter()
    funcion()
    logger.info("%s: completado en %.1f s", nombre, time.perf_counter() - inicio)


def preparar(reconstruir=False):
    """Ejecuta la ingesta y el entrenamiento cuando faltan sus resultados (o si se pide)."""
    # El entrenamiento lee dataset_modelado.csv, que genera la ingesta.
    falta_ingesta = not DB_PATH.exists() or not train.RUTA_DATASET.exists()
    if reconstruir or falta_ingesta:
        ejecutar_paso("Ingesta", ingest.main)
    else:
        logger.info("Ingesta: se reutiliza la base de datos existente (%s)", DB_PATH)

    if reconstruir or falta_ingesta or not MODEL_PATH.exists():
        ejecutar_paso("Entrenamiento", train.main)
    else:
        logger.info("Entrenamiento: se reutiliza el modelo existente (%s)", MODEL_PATH)


def main(argumentos=None):
    """Punto de entrada de python -m src.run."""
    opciones = leer_argumentos(argumentos)
    preparar(opciones.reconstruir)
    if opciones.solo_preparar:
        logger.info("Datos y modelo listos. Para arrancar el servidor: python -m src.run")
        return

    direccion = "localhost" if opciones.host in {"127.0.0.1", "0.0.0.0"} else opciones.host
    logger.info("Dashboard en http://%s:%s | API en http://%s:%s/docs", direccion, opciones.puerto, direccion, opciones.puerto)
    uvicorn.run("src.backend.main:app", host=opciones.host, port=opciones.puerto)


if __name__ == "__main__":
    main()
