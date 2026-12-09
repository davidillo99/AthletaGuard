"""Punto de entrada: crea la aplicación FastAPI y sirve la API y el dashboard.

Uso recomendado desde la raíz del repositorio: python -m src.run
(prepara los datos y el modelo si faltan y arranca el servidor).
Alternativa, con datos y modelo ya generados: uvicorn src.backend.main:app
"""

import time
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from src.backend.api import router
from src.backend.services import base_datos_disponible, migrar_base_datos, obtener_modelo
from src.config import HOST, PORT, RAIZ
from src.logs import configurar_logs

logger = configurar_logs().getChild("api")

# Rutas de la API que se registran en el log. Los archivos del dashboard no.
RUTAS_API = ("/health", "/model", "/athletes", "/predict")

# Cabeceras de seguridad básicas: el navegador no adivina tipos de archivo,
# la página no se puede incrustar en otra web y no se envía la URL a terceros.
CABECERAS_SEGURIDAD = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}


@asynccontextmanager
async def ciclo_de_vida(app):
    """Al arrancar: migra una base de datos antigua y carga el modelo, para que la
    primera predicción no tarde más."""
    migrar_base_datos()
    artefacto = obtener_modelo()
    logger.info(
        "Servidor iniciado | base de datos: %s | modelo: %s",
        "disponible" if base_datos_disponible() else "NO disponible",
        f"{artefacto['modelo']} v{artefacto['version']}" if artefacto else "NO cargado",
    )
    yield
    logger.info("Servidor detenido")


app = FastAPI(
    title="AthletaGuard API",
    description=(
        "API de AthletaGuard. Las predicciones son orientativas y "
        "nunca constituyen un diagnóstico médico."
    ),
    version="1.1",
    lifespan=ciclo_de_vida,
)


@app.middleware("http")
async def registrar_y_proteger(request: Request, call_next):
    """Añade las cabeceras de seguridad y registra método, ruta, código y duración."""
    inicio = time.perf_counter()
    respuesta = await call_next(request)
    respuesta.headers.update(CABECERAS_SEGURIDAD)
    if request.url.path.startswith(RUTAS_API):
        duracion_ms = (time.perf_counter() - inicio) * 1000
        nivel = logger.warning if respuesta.status_code >= 400 else logger.info
        nivel("%s %s -> %s (%.1f ms)", request.method, request.url.path, respuesta.status_code, duracion_ms)
    return respuesta


app.include_router(router)

# El dashboard se monta el último: si no, "/" taparía las rutas de la API.
# Se sirve desde el mismo servidor, por lo que no hace falta configurar CORS.
app.mount("/", StaticFiles(directory=RAIZ / "src" / "frontend", html=True), name="frontend")


if __name__ == "__main__":
    # Arranca solo el servidor, respetando HOST y PORT. Para preparar también
    # los datos y el modelo, usa python -m src.run.
    uvicorn.run(app, host=HOST, port=PORT)
