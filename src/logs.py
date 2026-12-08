"""Configuración común de logs: consola y archivo rotativo en logs/athletaguard.log."""

import logging
from logging.handlers import RotatingFileHandler

from src.config import LOG_LEVEL, LOG_PATH

FORMATO = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"


def configurar_logs():
    """Prepara el logger "athletaguard". Llamarla varias veces no duplica la salida."""
    logger = logging.getLogger("athletaguard")
    if logger.handlers:
        return logger

    logger.setLevel(LOG_LEVEL)
    # No se propaga al logger raíz para no repetir cada línea en la consola de uvicorn.
    logger.propagate = False
    formato = logging.Formatter(FORMATO, datefmt="%Y-%m-%d %H:%M:%S")

    consola = logging.StreamHandler()
    consola.setFormatter(formato)
    logger.addHandler(consola)

    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        # Hasta 3 archivos de 1 MB: los logs no crecen sin límite.
        archivo = RotatingFileHandler(LOG_PATH, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
        archivo.setFormatter(formato)
        logger.addHandler(archivo)
    except OSError as error:
        # Sin permiso de escritura, la aplicación sigue funcionando con logs solo en consola.
        logger.warning("No se puede escribir el archivo de logs %s: %s", LOG_PATH, error)
    return logger
