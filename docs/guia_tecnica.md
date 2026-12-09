# Guía técnica

Referencia para quien mantenga o amplíe AthletaGuard. La arquitectura y su comparación con el diseño de NF2 están en [arquitectura.md](arquitectura.md).

## 1. Módulos

| Módulo | Responsabilidad |
|---|---|
| `src/config.py` | Lee `DB_PATH`, `MODEL_PATH`, `PORT`, `HOST`, `LOG_PATH` y `LOG_LEVEL` del entorno o de `.env`; rutas relativas a la raíz |
| `src/logs.py` | Logger `athletaguard`: consola y archivo rotativo (3 × 1 MB) |
| `src/run.py` | Arranque con un solo comando: ingesta y entrenamiento si faltan, y servidor |
| `src/pipeline/ingest.py` | Lee SoccerMon, limpia, informa de los descartes, recrea SQLite y conserva las predicciones |
| `src/pipeline/features.py` | 21 features por jugadora y día (7 de carga, 14 de bienestar) y etiqueta a t+1 |
| `src/pipeline/train.py` | `TimeSeriesSplit` sobre fechas únicas, umbrales, evaluación en test y guardado del modelo y las métricas |
| `src/backend/main.py` | Aplicación FastAPI, ciclo de vida (migración y carga del modelo), middleware de logs y cabeceras de seguridad, dashboard estático |
| `src/backend/api.py` | Endpoints y traducción de errores a códigos HTTP |
| `src/backend/models.py` | Esquemas Pydantic y DDL de SQLite |
| `src/backend/services.py` | Acceso a datos, caché del modelo, inferencia e información del modelo |
| `src/frontend/` | `index.html`, `app.js`, `styles.css` y Chart.js 4.4.9 local |

## 2. Flujo de una predicción

1. `POST /predict` recibe `{"id_deportista": 2, "fecha": "2021-10-15"}`. Pydantic rechaza con 422 un id ≤ 0, una fecha mal formada o un campo desconocido.
2. `services.predecir` comprueba que la deportista existe (404) y que el día tiene 28 días de historial y no está en una racha sin seguimiento (422).
3. Lee de `metricas_derivadas` las features ya calculadas por el pipeline. **La API no recalcula features**, y la lista de columnas sale del propio `.joblib`, así que entrenamiento e inferencia no pueden divergir.
4. El pipeline guardado (imputador de mediana + Random Forest) devuelve la probabilidad, y `clasificar_riesgo` la convierte en nivel con los umbrales guardados junto al modelo (moderado 0,376; alto 0,523).
5. La predicción se guarda con `INSERT … ON CONFLICT (id_deportista, fecha, version) DO UPDATE … RETURNING`: repetirla actualiza la fila existente.
6. Se registra en el log y se devuelve con el aviso no médico.

## 3. API

| Método y ruta | Respuesta | Errores |
|---|---|---|
| `GET /health` | Estado `ok` o `degradado`, base de datos, modelo y versión | — (siempre 200) |
| `GET /model` | Modelo, versión, fecha de entrenamiento, umbrales, AUC-PR de test (global, persistencia, dummy y por equipo), predicciones registradas | 503 |
| `GET /athletes` | Deportistas con su periodo de datos | 503 |
| `GET /athletes/{id}/history?desde&hasta` | Métricas, carga semanal, bienestar, sesiones y predicciones | 404, 422, 503 |
| `POST /predict` | Predicción guardada | 404, 422, 503 |

Documentación interactiva en `/docs` (Swagger).

## 4. Base de datos

Tablas: `deportista`, `sesion`, `bienestar`, `metricas_derivadas` y `prediccion`, con claves foráneas activadas (`PRAGMA foreign_keys = ON`). El índice único `(id_deportista, fecha, version)` de `prediccion` impide duplicados. Una base de datos de NF3, sin ese índice, se migra al arrancar el servidor: se conservan las predicciones más recientes y se crea el índice.

La ingesta recrea la base de datos, pero antes lee las predicciones guardadas y las vuelve a insertar (solo las de deportistas que siguen existiendo).

## 5. Versionado del modelo y MLOps

- **Versión:** constante `VERSION` en `train.py` (actual: `1.0`). Se guarda en el `.joblib`, en `models/metadata.json` (versionado en Git), en cada predicción y en el nombre del archivo de métricas.
- **Métricas:** `docs/experiments/metricas_v1.0.json` y `.md`: AUC-PR, recall, precisión y F1 por umbral, referencias, resultados por nivel y por equipo, e importancias. `GET /model` y el panel del dashboard muestran el resumen.
- **Logs:** arranque, peticiones (método, ruta, código y ms) y predicciones (deportista, fecha, probabilidad, riesgo y versión).
- **Reentrenamiento:** manual, con `python -m src.run --reconstruir`. No es automático porque el dataset es estático (2020–2021): no llegan datos nuevos que justifiquen un reentrenamiento programado.
- **Para subir de versión:** cambiar `VERSION`, reentrenar y commitear `metadata.json` y las métricas nuevas. Las predicciones antiguas conservan su versión.

## 6. Pruebas

| Archivo | Qué cubre |
|---|---|
| `tests/test_features.py` | Ventanas, etiqueta y ausencia de información futura |
| `tests/test_pipeline.py` | Limpieza, partición temporal, umbrales, conservación de predicciones y modelo guardado |
| `tests/test_api.py` | Endpoints, errores 404/422/503, idempotencia, migración, cabeceras y `/model` |
| `tests/test_run.py` | Decisiones del arranque y opciones de la línea de comandos |
| `tests/test_navegador.py` | Dashboard en un navegador real con Playwright: carga, predicción, error y calendarios |

Las pruebas usan bases de datos y modelos temporales: nunca tocan los datos reales. GitHub Actions las ejecuta en cada push y pull request.

## 7. Cómo ampliar

- **Nueva feature:** añadirla en `features.py` (lista `FEATURES`) y como columna en `metricas_derivadas` (`models.py`), reentrenar y subir `VERSION`.
- **Nuevo endpoint:** la lógica en `services.py`, el esquema en `models.py`, la ruta en `api.py` y su prefijo en `RUTAS_API` (`main.py`) para que se registre en el log.
- **Cambiar a PostgreSQL:** el acceso a datos está concentrado en `services.py` y `ingest.guardar_en_sqlite`.
