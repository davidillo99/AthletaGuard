# AthletaGuard

Sistema de analítica deportiva que, a partir de series temporales de carga de entrenamiento y bienestar, estima un **riesgo de sobrecarga (bajo, moderado o alto)**, expresado como indicador de fatiga percibida para el día siguiente, y lo muestra en un dashboard.

> **Aviso:** las predicciones son orientativas. **No son un diagnóstico médico** ni sustituyen el criterio profesional. El modelo no predice lesiones.

## Integrantes

| Integrante | Rol |
|---|---|
| David | Project Lead & ML Engineer / Data Scientist |
| Iván | Backend & Data Pipeline Engineer |
| Arnau | Frontend Specialist & BI / UI Analyst |

## Arquitectura

```text
Datos (SoccerMon) -> Feature Engineering -> Modelo ML -> API FastAPI -> Persistencia SQLite -> Dashboard
```

La explicación completa y la comparación con el diseño de NF2 están en [docs/arquitectura.md](docs/arquitectura.md).

## Tecnologías

Python 3.14, pandas, NumPy, scikit-learn, joblib, FastAPI, Uvicorn, Pydantic, SQLite, HTML, JavaScript, Chart.js 4.4.9 (incluido en el repositorio), pytest y Docker.

## Requisitos previos

- **Python 3.14** (o 3.13 como alternativa). El proyecto se ha probado con Python 3.14 en Windows 11.
- **Git.**
- **Conexión a internet** solo para clonar e instalar dependencias. El dashboard funciona sin internet.
- No hacen falta Node ni un servidor de base de datos. Docker es opcional.

## Puesta en marcha con un solo comando

La base de datos y el modelo no se versionan: el arranque los genera la primera vez y los reutiliza en las siguientes.

### Windows (PowerShell)

```powershell
git clone https://github.com/davidillo99/AthletaGuard.git
cd AthletaGuard
.\start.ps1
```

`start.ps1` crea el entorno virtual `.venv` con Python 3.14 (o 3.13), instala las dependencias solo si cambia `requirements.txt` y ejecuta `python -m src.run`. Si PowerShell bloquea el script, usa `powershell -ExecutionPolicy Bypass -File .\start.ps1`.

### Linux y macOS

```bash
git clone https://github.com/davidillo99/AthletaGuard.git
cd AthletaGuard
./start.sh
```

`start.sh` es el equivalente de `start.ps1`. **No se ha probado** en Linux ni en macOS.

### Docker

```bash
docker compose up --build
```

La imagen usa `python:3.14-slim`, escucha en `0.0.0.0:8000` dentro del contenedor y ejecuta `python -m src.run`. Las carpetas `data/processed`, `models` y `logs` se montan como volúmenes, así que la base de datos (con las predicciones), el modelo y los logs se conservan al parar el contenedor. Para detenerlo: `Ctrl+C` o `docker compose down`.

### Qué hace `python -m src.run`

1. Si falta la base de datos o `data/processed/dataset_modelado.csv`, ejecuta la ingesta.
2. Si falta el modelo (o se acaba de repetir la ingesta), entrena.
3. Arranca la API y el dashboard con Uvicorn, usando `HOST` y `PORT`.

| Opción | Efecto |
|---|---|
| `--reconstruir` | Repite la ingesta y el entrenamiento aunque ya existan |
| `--solo-preparar` | Prepara datos y modelo sin arrancar el servidor |
| `--host 0.0.0.0` | Cambia la interfaz de red (por defecto, `HOST`) |
| `--puerto 9000` | Cambia el puerto (por defecto, `PORT`) |

Las opciones también se pasan a los scripts: `.\start.ps1 --reconstruir`.

### Uso

| Dirección | Contenido |
|---|---|
| <http://localhost:8000> | Dashboard |
| <http://localhost:8000/docs> | Documentación interactiva de la API (Swagger) |
| <http://localhost:8000/health> | Estado del servicio |

Para detener el servidor, pulsa `Ctrl+C`.

### Ejecución paso a paso (alternativa)

Con el entorno virtual activado, los pasos se pueden lanzar por separado:

| Comando | Qué hace | Duración aproximada |
|---|---|---|
| `python -m src.pipeline.ingest` | Limpia los datos, calcula las features y recrea la base de datos | Unos segundos |
| `python -m src.pipeline.train` | Entrena y evalúa el modelo y guarda sus métricas | Menos de 1 minuto |
| `uvicorn src.backend.main:app` | Arranca solo la API y el dashboard (no lee `PORT`: usa `--port`) | Unos segundos |

Repetir la ingesta recrea la base de datos, pero **conserva las predicciones guardadas** de las deportistas que siguen existiendo.

## Variables de entorno

Son opcionales: sin ellas se usan los valores por defecto. Para cambiarlas, copia `.env.example` como `.env`. El proyecto no necesita secretos.

| Variable | Valor por defecto | Uso |
|---|---|---|
| `DB_PATH` | `data/processed/athletaguard.db` | Base de datos SQLite |
| `MODEL_PATH` | `models/modelo.joblib` | Modelo entrenado |
| `PORT` | `8000` | Puerto del servidor |
| `HOST` | `127.0.0.1` | Interfaz de red: `127.0.0.1` solo admite conexiones del propio equipo; la imagen de Docker usa `0.0.0.0` |
| `LOG_PATH` | `logs/athletaguard.log` | Archivo de logs |
| `LOG_LEVEL` | `INFO` | Nivel de detalle: `DEBUG`, `INFO`, `WARNING` o `ERROR` |

## Logs

Los mensajes se muestran en la consola y se guardan en `logs/athletaguard.log`, que rota al llegar a 1 MB y conserva 3 copias anteriores. La carpeta `logs/` no se versiona. Se registran:

- los pasos del arranque (ingesta, entrenamiento o reutilización) y su duración;
- el estado de la base de datos y del modelo al iniciar el servidor;
- cada petición a la API, con método, ruta, código de respuesta y duración en milisegundos;
- cada predicción, con deportista, fecha, probabilidad, riesgo y versión del modelo.

Ejemplo:

```text
2026-12-08 20:01:37 | INFO    | athletaguard.servicios | Predicción 3 | deportista 3 | fecha 2021-12-15 | probabilidad 0.532 | riesgo alto | modelo v1.0
2026-12-08 20:01:37 | INFO    | athletaguard.api | POST /predict -> 200 (79.7 ms)
```

## API

| Método y ruta | Descripción |
|---|---|
| `POST /predict` | Recibe `{"id_deportista": 2, "fecha": "2021-10-15"}` (la fecha es opcional) y devuelve el riesgo, la probabilidad y el aviso; guarda la predicción |
| `GET /athletes` | Lista las deportistas |
| `GET /athletes/{id}/history` | Métricas, carga semanal, bienestar, sesiones y predicciones; admite `desde` y `hasta` |
| `GET /health` | Estado de la base de datos y del modelo |
| `GET /model` | Modelo en servicio: versión, fecha de entrenamiento, umbrales, AUC-PR de test (global, referencias y por equipo) y número de predicciones registradas |

Errores: `422` si la entrada no es válida o no se puede predecir para esa fecha, `404` si la deportista no existe y `503` si falta el modelo o la base de datos.

Repetir una predicción para la misma deportista, fecha y versión del modelo actualiza la fila existente en lugar de crear otra. Todas las respuestas incluyen las cabeceras `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` y `Referrer-Policy: no-referrer`.

## Pruebas

Con el entorno activado:

```text
python -m pytest
```

Hay 52 pruebas: features, limpieza y entrenamiento (`test_features.py`, `test_pipeline.py`), API (`test_api.py`), arranque (`test_run.py`) y **4 pruebas de interacción en un navegador real** (`test_navegador.py`). La prueba del modelo real se omite si todavía no se ha ejecutado el entrenamiento.

Las pruebas de navegador usan Playwright, que es opcional y no lo necesita la aplicación:

```text
python -m pip install -r requirements-dev.txt
python -m playwright install chromium   # no hace falta si Microsoft Edge está instalado
```

Sin Playwright, esas 4 pruebas se omiten. **Integración continua:** GitHub Actions (`.github/workflows/pruebas.yml`) ejecuta la suite completa, incluidas las pruebas de navegador, en cada push y pull request.

El resultado de la última ejecución está en [docs/evidencias/pytest_resultado.txt](docs/evidencias/pytest_resultado.txt).

## Documentación

| Documento | Contenido |
|---|---|
| [docs/guia_usuario.md](docs/guia_usuario.md) | Uso del dashboard paso a paso |
| [docs/guia_tecnica.md](docs/guia_tecnica.md) | Módulos, flujo de una predicción, API, base de datos, pruebas y versionado del modelo |
| [docs/guia_despliegue.md](docs/guia_despliegue.md) | Ejecución local, Docker y por qué no se despliega en la nube |
| [docs/arquitectura.md](docs/arquitectura.md) | Arquitectura final y comparación con el diseño de NF2 |
| [docs/limitaciones.md](docs/limitaciones.md) | Limitaciones conocidas |
| [CHANGELOG.md](CHANGELOG.md) | Cambios de cada versión |

## Estructura del repositorio

```text
data/raw/        Datos originales sin modificar, con su ficha y licencia
data/processed/  Datos limpios y base de datos (se generan, no se versionan)
models/          Modelo entrenado (se genera) y metadata.json
src/config.py    Configuración por variables de entorno
src/logs.py      Configuración de logs (consola y archivo rotativo)
src/run.py       Arranque con un solo comando
src/pipeline/    Ingesta, features y entrenamiento
src/backend/     API FastAPI, esquemas y servicios
src/frontend/    Dashboard en HTML, JavaScript y Chart.js
tests/           Pruebas automatizadas (incluidas las de navegador)
.github/workflows/  Integración continua (GitHub Actions)
requirements-dev.txt  Dependencias de desarrollo (Playwright)
notebooks/       Exploración reproducible de los datos
environment/     Versión de Python utilizada
docs/            Documentos de NF1 y NF2, documentación de NF3, experimentos y evidencias
start.ps1        Arranque en Windows
start.sh         Arranque en Linux y macOS (no probado)
Dockerfile       Imagen de la aplicación
docker-compose.yml  Arranque con Docker y volúmenes
```

El árbol completo y la explicación por módulo están en [docs/estructura_repo.txt](docs/estructura_repo.txt).

## Datos y licencia

Se utiliza el subconjunto subjetivo de **SoccerMon**, con licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/):

> Midoglu C, Winther AK, Boeker M, et al. *A large-scale multivariate soccer athlete health, performance, and position monitoring dataset.* Scientific Data. 2024;11:553. doi:[10.1038/s41597-024-03386-x](https://doi.org/10.1038/s41597-024-03386-x). Dataset: doi:[10.5281/zenodo.10033832](https://doi.org/10.5281/zenodo.10033832).

Los archivos originales están en `data/raw/subjective/` sin modificar, con identificadores anónimos. Más detalle en [data/raw/README.md](data/raw/README.md).

Chart.js 4.4.9 se incluye en `src/frontend/chart.umd.js` bajo licencia MIT.

## Estado actual

- **Completo:** ciclo datos → features → modelo → API → persistencia → dashboard, reproducible desde cero y arrancable con un solo comando (`.\start.ps1` o `python -m src.run`).
- **Versión entregada:** tag `v1.0.0` (ver [CHANGELOG.md](CHANGELOG.md)).
- **Resultado en test (01/07/2021 a 31/12/2021):** AUC-PR de 0,470, frente a 0,246 de la referencia de persistencia y 0,156 de la Dummy. Detalle en [docs/experiments/metricas_v1.0.md](docs/experiments/metricas_v1.0.md).
- **Limitaciones principales:** el modelo predice fatiga percibida, no lesiones; en riesgo alto, unas 6 de cada 10 alertas son falsas; rinde peor en uno de los equipos; y la carga aporta poco frente al bienestar. La lista completa está en [docs/limitaciones.md](docs/limitaciones.md).
