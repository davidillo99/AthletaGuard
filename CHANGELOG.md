# Cambios

## v1.0.0 · Entrega final NF4 (10/12/2026)

Versión de la aplicación 1.1, con el mismo modelo (Random Forest v1.0, AUC-PR de test 0,470).

### Automatización
- Arranque con un solo comando: `.\start.ps1` en Windows o `python -m src.run` (ingesta y entrenamiento solo si faltan, y servidor). Opciones `--reconstruir`, `--solo-preparar`, `--host` y `--puerto`.
- `start.sh` para Linux y macOS (no probado).
- `Dockerfile` y `docker-compose.yml` (no verificados en el equipo de desarrollo).
- Integración continua con GitHub Actions: la suite completa en cada push y pull request.

### Errores corregidos
- Repetir una predicción creaba otra fila: ahora se actualiza la existente (índice único y `ON CONFLICT`). Las bases de datos antiguas se migran al arrancar.
- Volver a ejecutar la ingesta borraba las predicciones: ahora se conservan.
- `uvicorn` no leía la variable `PORT`: `python -m src.run` usa `PORT` y `HOST`.
- Los calendarios admitían días sin datos: ahora se limitan al periodo de la jugadora.

### Nuevo
- `GET /model`: versión, fecha de entrenamiento, umbrales, AUC-PR de test (global, referencias y por equipo) y predicciones registradas.
- Panel "Modelo en servicio" en el dashboard y estado "Calculando..." en el botón de predicción.
- Logs en consola y en `logs/athletaguard.log` (rotativo): arranque, peticiones con su duración y predicciones.
- Cabeceras de seguridad: `X-Content-Type-Options`, `X-Frame-Options` y `Referrer-Policy`.
- 4 pruebas de interacción en navegador con Playwright (sugerencia de la corrección de NF3) y 17 pruebas nuevas de API, pipeline y arranque: de 31 a 52.
- Documentación final: guía de usuario, guía técnica, guía de despliegue y arquitectura actualizada.

## NF3 · Producto funcional en local (09/11/2026)
- Ingesta, 21 features, Random Forest con validación temporal, API FastAPI, SQLite y dashboard.
- Sin tag: la corrección revisó `main` en `7aea617`.
